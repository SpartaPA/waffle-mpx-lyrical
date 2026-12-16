"""Build one physical picking station. No runtime object or base pose commands."""
import numpy as np
import omni.usd
from pxr import Gf, PhysxSchema, UsdGeom, UsdPhysics, UsdShade

from actions import JOINTS
from factory import SITES, layout, rgb

TABLE = .040
SIDE = .020
PAD = .070
START = (.215, -.024, TABLE + SIDE / 2 + .002)
ROOT = "/World/Lab"
CARGO = ROOT + "/Load"


def shape(stage, path, kind, pos, dims, color, collision=False):
    geom = getattr(UsdGeom, kind).Define(stage, path)
    geom.AddTranslateOp().Set(Gf.Vec3d(*map(float, pos)))
    if kind == "Cube":
        geom.CreateSizeAttr(1.)
        geom.AddScaleOp().Set(Gf.Vec3f(*map(float, dims)))
    else:
        geom.CreateRadiusAttr(float(dims[0]))
        if kind == "Cylinder":
            geom.CreateHeightAttr(float(dims[2]))
    geom.CreateDisplayColorAttr([Gf.Vec3f(*rgb(color))])
    if collision:
        UsdPhysics.CollisionAPI.Apply(geom.GetPrim())
    return geom.GetPrim()


def material(stage, name, friction, combine):
    mat = UsdShade.Material.Define(stage, ROOT + "/" + name)
    api = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
    api.CreateStaticFrictionAttr(friction)
    api.CreateDynamicFrictionAttr(friction)
    api.CreateRestitutionAttr(0.)
    PhysxSchema.PhysxMaterialAPI.Apply(mat.GetPrim()).CreateFrictionCombineModeAttr(combine)
    return mat


def setup_robot(stage, prims):
    # The rear ball casters are approximated by boxes in the URDF.
    tire = material(stage, "Tire", 1., "max")
    caster = material(stage, "Caster", 0., "min")
    liner = material(stage, "Liner", 1., "average")
    UsdPhysics.MaterialAPI(liner.GetPrim()).CreateStaticFrictionAttr(1.2)
    for prim in prims:
        name = prim.GetName()
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            parent = prim.GetParent().GetName()
            if parent.startswith("wheel_"):
                UsdShade.MaterialBindingAPI.Apply(prim).Bind(tire, materialPurpose="physics")
            elif parent == "base_footprint" and prim.IsA(UsdGeom.Cube):
                center = prim.GetAttribute("xformOp:translate").Get()
                scale = prim.GetAttribute("xformOp:scale").Get()
                if center and scale and center[2] - scale[2]/2 < .01:
                    UsdShade.MaterialBindingAPI.Apply(prim).Bind(caster, materialPurpose="physics")
        if prim.IsA(UsdPhysics.RevoluteJoint) and name in JOINTS[:4]:
            drive = UsdPhysics.DriveAPI.Apply(prim, "angular")
            drive.CreateStiffnessAttr(1.75)
            drive.CreateDampingAttr(.085)
        if prim.IsA(UsdPhysics.PrismaticJoint) and name in ("gripper_left_joint", "gripper_right_joint"):
            drive = UsdPhysics.DriveAPI.Apply(prim, "linear")
            drive.CreateStiffnessAttr(1200.)
            drive.CreateDampingAttr(12.)
    fingers = []
    for side, sign in [("left", 1), ("right", -1)]:
        finger = next(p for p in prims if p.GetName() == f"gripper_{side}_link"
                      and p.HasAPI(UsdPhysics.RigidBodyAPI))
        fingers.append(str(finger.GetPath()))
        pad = shape(stage, fingers[-1]+"/Pad", "Cube", (.055, -sign*.002, 0),
                    (.021, .016, .016), "gray", True)
        UsdShade.MaterialBindingAPI.Apply(pad).Bind(liner, materialPurpose="physics")
    return fingers


def load_type(site, part):
    if site == "parcel" or (site, part) in {("pharma", 4), ("dairy", 4), ("machine", 4), ("recycle", 3)}:
        return "box"
    if (site, part) in {("dairy", 1), ("dairy", 2), ("dairy", 3), ("pharma", 1), ("pharma", 3),
                        ("recycle", 1), ("recycle", 2), ("recycle", 4), ("auto", 3)}:
        return "cylinder"
    return "fixture"


def decorate(stage, site, part):
    # Static machinery is scenery. Only the tabletop, load and robot need contacts.
    parts, _, _ = layout(site)
    selected = []
    for i, (group, kind, pos, dims, color) in enumerate(parts):
        if group == f"Part_{part:02d}":
            selected.append((kind, np.array(pos), np.array(dims), color))
        if pos[2] > -.8:
            shape(stage, f"{ROOT}/Line/P{i}", kind, np.array(pos)*.39 + [-.23, .58, .316],
                  np.array(dims)*.39, color)
    # The main body is scaled to match its 20 mm collision proxy. Small details are visual.
    origin = np.array([(-1.5 + part - 1)*.32, (.047, -.062, .04, -.038)[part-1], 0])
    body = load_type(site, part)
    if body == "cylinder":
        radius, _, height = selected[0][2]
        factor = np.array([SIDE/(2*radius), SIDE/(2*radius), SIDE/height])
        bottom = -SIDE/2
    elif body == "box":
        factor = SIDE / selected[0][2]
        bottom = -SIDE/2
    else:
        factor = .063
        bottom = SIDE/2
    for i, (kind, pos, dims, color) in enumerate(selected):
        shape(stage, f"{CARGO}/Stock{i}", kind, (pos-origin)*factor + [0, 0, bottom],
              dims*factor, color)


def build(args, goal):
    ctx = omni.usd.get_context()
    if not ctx.open_stage(str(args.scene.resolve())):
        raise RuntimeError("Waffle 장면을 열 수 없습니다.")
    stage = ctx.get_stage()
    prims = list(stage.Traverse())
    robot = next(p for p in prims if p.HasAPI(UsdPhysics.ArticulationRootAPI))
    fingers = setup_robot(stage, prims)
    UsdGeom.Gprim(stage.GetPrimAtPath("/World/Floor")).CreateDisplayColorAttr([Gf.Vec3f(*rgb("floor"))])
    shape(stage, ROOT+"/Table", "Cube", (.237, 0, TABLE/2), (.158, .17, TABLE), "ink", True)
    shape(stage, ROOT+"/Edge", "Cube", (.237, -.0851, .027), (.158, .001, .008), "yellow")
    # Flush painted target, not a bump in the wheel path.
    shape(stage, ROOT+"/Goal", "Cube", (*goal, .00005), (PAD, PAD, .0001), "lime")
    for i, y in enumerate((-.20, .20)):
        shape(stage, ROOT+f"/Lane{i}", "Cube", (-.23, y, .00005), (1.36, .008, .0001), "yellow")
    cargo = UsdGeom.Xform.Define(stage, CARGO)
    cargo.AddTranslateOp().Set(Gf.Vec3d(*START))
    UsdPhysics.RigidBodyAPI.Apply(cargo.GetPrim())
    PhysxSchema.PhysxRigidBodyAPI.Apply(cargo.GetPrim()).CreateSleepThresholdAttr(0.)
    PhysxSchema.PhysxContactReportAPI.Apply(cargo.GetPrim()).CreateThresholdAttr(0.)
    UsdPhysics.MassAPI.Apply(cargo.GetPrim()).CreateMassAttr(args.grams / 1000.)
    body = load_type(args.site, args.part)
    kind = "Cylinder" if body == "cylinder" else "Cube"
    dims = (SIDE/2, SIDE/2, SIDE) if body == "cylinder" else (SIDE,)*3
    solid = shape(stage, CARGO+"/Solid", kind, (0, 0, 0), dims, SITES[args.site][1], True)
    if body != "fixture":
        UsdGeom.Imageable(solid).MakeInvisible()
    decorate(stage, args.site, args.part)
    return stage, str(robot.GetPath()), fingers
