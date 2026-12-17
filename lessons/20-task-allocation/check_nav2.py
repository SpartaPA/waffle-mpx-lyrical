"""Read-only diagnostics for the four simulation domains. Never sends a goal."""

import time
from contextlib import ExitStack

from rclpy.executors import SingleThreadedExecutor
from lifecycle_msgs.srv import GetState
from rclpy.context import Context
from rclpy.node import Node


def check_robot(number):
    domain = 80 + number
    with ExitStack() as cleanup:
        context = Context()
        context.init(args=[], domain_id=domain)
        cleanup.callback(context.try_shutdown)
        node = Node("arena_diagnostics", context=context)
        cleanup.callback(node.destroy_node)
        executor = SingleThreadedExecutor(context=context)
        executor.add_node(node)
        cleanup.callback(executor.shutdown)
        expected = f"waffle{number}_rmf_bridge"
        for name in ["map_server", "planner_server", "controller_server", "bt_navigator"]:
            service = node.create_client(GetState, f"/{name}/get_state")
            if not service.wait_for_service(timeout_sec=4.):
                raise RuntimeError(f"{domain} {name} 응답 없음")
            call = service.call_async(GetState.Request())
            executor.spin_until_future_complete(call, timeout_sec=4.)
            if not call.done() or call.result().current_state.label != "active":
                raise RuntimeError(f"{domain} {name} 비활성")
        end = time.monotonic()+3
        while time.monotonic() < end:
            if (node.count_publishers('/navigate_to_pose/_action/status') == 1
                    and expected in node.get_node_names() and node.count_publishers('/scan') == 1
                    and node.count_publishers('/cmd_vel') == 1):
                print(f"waffle{number}   {domain}   지도·계획·제어·내비게이터 active   /navigate_to_pose 1개")
                return
            time.sleep(.1)
        raise RuntimeError(f"{domain} {expected} 또는 토픽 수 확인 필요")


if __name__ == "__main__":
    try:
        for number in range(1, 5):
            check_robot(number)
    except RuntimeError as exc:
        raise SystemExit(str(exc))
