"""Run closed-loop commands against Isaac's articulation and measure the free rigid load."""
import csv
import math

import numpy as np
import omni.timeline
from isaacsim.core.experimental.prims import Articulation, RigidPrim

from actions import JOINTS, LOW, HIGH
from color_teacher import arm_action
from grade import Grade, check, grip, wheel_targets
from station import CARGO, PAD, SIDE, START, TABLE, build, load_type

DT = .25


def pose(body):
    return tuple(v.numpy()[0].astype(float) for v in body.get_world_poses())


def fingertips(fingers):
    points = []
    for finger in fingers:
        pos, (w, x, y, z) = pose(finger)
        axis = np.array([1-2*(y*y+z*z), 2*(x*y+w*z), 2*(x*z-w*y)])
        points.append(pos + .0443*axis)
    return np.mean(points, axis=0)


def inside_square(p, quat, goal):
    w, x, y, z = quat
    rx = [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)]
    ry = [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)]
    half = .5*SIDE*np.abs([rx, ry]).sum(axis=1)
    return bool(np.all(np.abs(p[:2]-goal) + half <= PAD/2))


def run(app, args, code):
    goal = np.array([.218 - args.distance, .008])
    stage, root, paths = build(args, goal)
    camera = None
    if args.show or args.record:
        from camera import Camera
        camera = Camera(stage, args)
    clock = omni.timeline.get_timeline_interface()
    clock.set_target_framerate(60)
    clock.play()

    def advance(seconds, sample=None):
        prev = clock.get_current_time()
        end = prev + seconds
        for _ in range(math.ceil(seconds*240)+120):
            if not app.is_running():
                raise RuntimeError("실행 창이 닫혔습니다.")
            app.update()
            now = clock.get_current_time()
            if sample and now > prev:
                sample(now-prev)
            if now >= end - 1e-6:
                return
            prev = now
        raise RuntimeError("시뮬레이션 시간이 멈췄습니다. 재생 상태를 확인하세요.")

    cargo = RigidPrim(CARGO, contact_filter_paths=paths, max_contact_count=64)
    advance(.5)
    body = Articulation(root)
    fingers = [RigidPrim(path) for path in paths]
    controls = body.get_dof_indices(JOINTS)
    wheels = body.get_dof_indices(["wheel_left_joint", "wheel_right_joint"])
    right = body.get_dof_indices("gripper_right_joint")
    body.set_dof_velocity_targets([0., 0.], dof_indices=wheels)
    advance(.5)
    source = pose(cargo)[0]
    if np.linalg.norm(source-START) > .012:
        raise RuntimeError(f"시작 위치 확인 필요 {source}")
    grade = Grade(args.distance)
    start_time = clock.get_current_time()
    writer = None
    previous = False
    last = {}
    target = None

    def measure(dt):
        nonlocal writer, previous, last
        cargo_pos, rotation = pose(cargo)
        base = pose(body)[0]
        tip = fingertips(fingers)
        lin, ang = (np.linalg.norm(v.numpy()[0]) for v in cargo.get_velocities())
        forces = np.linalg.norm(cargo.get_contact_force_matrix(dt=1/60).numpy()[0], axis=1)
        actual = body.get_dof_positions(dof_indices=controls).numpy()[0]
        elapsed = clock.get_current_time() - start_time
        last = dict(t_s=elapsed, phase=phase, step=step, v_cmd=speed, w_cmd=turn,
                    base_x=base[0], base_y=base[1], load_x=cargo_pos[0], load_y=cargo_pos[1],
                    load_z=cargo_pos[2], goal_x=goal[0], goal_y=goal[1],
                    tip_x=tip[0], tip_y=tip[1], tip_z=tip[2], tip_gap_m=np.linalg.norm(tip-cargo_pos),
                    lift_m=cargo_pos[2]-source[2], left_N=forces[0], right_N=forces[1],
                    closed=closed, opening=previous and not closed, jaw_m=actual[-1],
                    inside=inside_square(cargo_pos, rotation, goal), speed_m_s=lin, angular_rad_s=ang)
        for i, joint in enumerate(JOINTS):
            last[joint] = actual[i]
            last[joint+"_cmd"] = target[i]
        previous = closed
        grade.update(last, dt)
        if writer is None:
            writer = csv.DictWriter(trace, fieldnames=list(last))
            writer.writeheader()
        writer.writerow(last)
        if camera:
            camera.capture(last)

    def command(xy, z, pitch):
        nonlocal target
        q = body.get_dof_positions(dof_indices=controls).numpy()[0]
        action = arm_action(xy, z, pitch, grip(closed), fingertips(fingers), q)
        limit = np.array([.35]*4+[.012])*DT
        target = q + np.clip(np.clip(action, LOW, HIGH)[2:]-q, -limit, limit)
        body.set_dof_position_targets(target.tolist(), dof_indices=controls)
        body.set_dof_position_targets([target[-1]], dof_indices=right)

    with (args.out/"trace.csv").open("w", newline="") as trace:
        phase = "pick"
        speed = turn = 0.
        for step in range(47):
            above, closed = code["pick"](step)
            command(source[:2], source[2]+.006+check(above, 0., .10, "집기 높이"), .80)
            advance(DT, measure)
        print("PICK", grade.report("pick"), flush=True)

        if args.task != "pick" and grade.picked and closed:
            phase = "drive"
            for step in range(120):
                base, (w, x, y, z) = pose(body)
                yaw = math.atan2(2*(w*z+x*y), 1-2*(y*y+z*z))
                error = -args.distance - float(base[0])
                speed, turn = code["drive"](error, float(base[1]), yaw)
                if abs(error) < .005 or (speed == 0 and turn == 0):
                    break
                body.set_dof_velocity_targets(wheel_targets(speed, turn), dof_indices=wheels)
                advance(DT, measure)
                if last["lift_m"] < .02:
                    break
            speed = turn = 0.
            body.set_dof_velocity_targets([0., 0.], dof_indices=wheels)
            advance(.5, measure)
            print("DRIVE", grade.report("drive"), flush=True)

        if args.task == "full" and grade.delivered:
            phase = "place"
            origin = source[:2] + pose(body)[0][:2]
            for step in range(48):
                align, lower, closed, retreat = code["place"](step)
                for ratio in (align, lower, retreat):
                    check(ratio, 0., 1., "동작 진행률")
                xy = origin*(1-align) + goal*align
                z = source[2]+.006+above - (TABLE+above)*lower + above*retreat
                command(xy, z, .80-.12*align)
                advance(DT, measure)
            advance(.75, measure)
    if camera:
        camera.finish()
    result = grade.report(args.task)
    result.update(load_type=load_type(args.site, args.part), goal_xy_m=goal.tolist(), initial_xyz_m=source.tolist(), final_xyz_m=pose(cargo)[0].tolist(),
                  final_xy_error_mm=round(float(np.linalg.norm(pose(cargo)[0][:2]-goal)*1000), 2),
                  sim_s=round(last["t_s"], 3))
    return result
