"""Read-only diagnostics for the four simulation domains. Never sends a goal."""

# 터미널 A에 READY gazebo가 뜨면 터미널 B에서 python3 ../20-task-allocation/check_nav2.py를 실행합니다.
# 네 줄이 모두 표시된 후 작업을 한 번 요청합니다. 이 검사는 상태만 읽습니다.

import time
from contextlib import ExitStack

from rclpy.executors import SingleThreadedExecutor
from lifecycle_msgs.srv import GetState
from rclpy.context import Context
from rclpy.node import Node


def check_robot(number):
    # 예를 들어 number=3이면 83번 도메인입니다. 부모 셸의 관제 도메인은 바뀌지 않습니다.
    domain = 80 + number
    # ExitStack은 정상 종료나 오류 시에 실행기와 노드, 통신 환경을 역순으로 정리합니다.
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
        # 네 노드를 기체별로 검사합니다. 첫 실패 메시지의 도메인과 노드 이름을 확인하세요.
        for name in ["map_server", "planner_server", "controller_server", "bt_navigator"]:
            service = node.create_client(GetState, f"/{name}/get_state")
            if not service.wait_for_service(timeout_sec=4.):
                raise RuntimeError(f"{domain} {name} 응답 없음")
            # 비동기 서비스 호출의 결과가 준비될 때까지 최대 4초 기다리고 active인지 확인합니다.
            call = service.call_async(GetState.Request())
            executor.spin_until_future_complete(call, timeout_sec=4.)
            if not call.done() or call.result().current_state.label != "active":
                raise RuntimeError(f"{domain} {name} 비활성")
        end = time.monotonic()+3
        while time.monotonic() < end:
            # 상태·스캔·속도 발행자 수와 브리지 이름을 함께 검사합니다. 여기서 목표를 전송하지 않습니다.
            if (node.count_publishers('/navigate_to_pose/_action/status') == 1
                    and expected in node.get_node_names() and node.count_publishers('/scan') == 1
                    and node.count_publishers('/cmd_vel') == 1):
                print(f"waffle{number}   {domain}   지도·계획·제어·내비게이터 active   /navigate_to_pose 1개")
                return
            time.sleep(.1)
        raise RuntimeError(f"{domain} {expected} 또는 토픽 수 확인 필요")


if __name__ == "__main__":
    try:
        # range(1, 5)는 1, 2, 3, 4를 순서대로 만듭니다.
        for number in range(1, 5):
            check_robot(number)
    except RuntimeError as exc:
        raise SystemExit(str(exc))
