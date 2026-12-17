"""Send patrol/cancel requests through the Open-RMF task API (RMF domain only)."""

# 사용 위치는 lessons/19-open-rmf의 터미널 B입니다. 관제 도메인을 A와 맞추고 READY 뒤에 한 번만 보내세요.
#   python3 task.py patrol goal1 --robot waffle1   1호기에 직접 요청
#   python3 task.py patrol goal1                   자동 배정 요청
#   python3 task.py workload                       네 목적지에 한 건씩 자동 요청
# 위 명령은 실제 요청을 전송합니다. 값을 계산해 보기만 할 때는 ../20-task-allocation/arena_cost.py를 쓰세요.

import argparse
import json
import time
import uuid

import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from rmf_fleet_msgs.msg import FleetState
from rmf_task_msgs.msg import ApiRequest, ApiResponse

# 리스트 컴프리헨션으로 1~4호기의 이름을 만듭니다. f 문자열 안의 {i}에 숫자가 들어갑니다.
ROBOTS = [f'waffle{i}' for i in range(1, 5)]
PLACES = [f'{point}{i}' for i in range(1, 5) for point in ('home', 'goal')]


# robot을 생략하면 기본값 None을 사용합니다. places는 graph.yaml에 등록된 지점 이름 목록입니다.
def patrol(places, robot=None):
    # //는 몫을 구합니다. 나노초를 1,000,000으로 나눠 요청 시각을 밀리초 정수로 만듭니다.
    now = time.time_ns() // 1_000_000
    # 파이썬 딕셔너리 안에 요청 내용을 한 단계 더 묶습니다. 기본 유형은 디스패처에 보내는 자동 요청입니다.
    request = {
        'type': 'dispatch_task_request',
        'request': {
            'unix_millis_request_time': now,
            # 이 시각부터 시작할 수 있습니다. 이미 맡은 작업이 있으면 실제 출발은 더 늦어질 수 있습니다.
            'unix_millis_earliest_start_time': now,
            'requester': 'waffle_lesson19',
            'category': 'patrol',
            # places 순서대로 한 번 순회합니다. 한 작업이 여러 Nav2 구간 목표로 나뉠 수 있습니다.
            'description': {'places': places, 'rounds': 1},
        },
    }
    # --robot을 주면 update가 type을 교체하고 플릿과 기체 이름을 추가합니다. 이때 담당자는 이미 정해졌습니다.
    if robot:
        request.update(type='robot_task_request', fleet='waffle', robot=robot)
    return request


def send(node, args):
    # 응답 구독과 요청 발행에 같은 QoS 설정을 씁니다. depth는 보관할 메시지 수입니다.
    qos = QoSProfile(depth=20, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    pub = node.create_publisher(ApiRequest, '/task_api_requests', qos)
    responses = {}
    active = set()

    # 콜백은 응답이 올 때 호출됩니다. 요청 ID를 키로 써서 다른 요청의 응답과 구별합니다.
    def received(msg):
        responses[msg.request_id] = json.loads(msg.json_msg)

    def fleet(msg):
        if msg.name == 'waffle':
            active.clear()
            active.update(r.name for r in msg.robots)

    node.create_subscription(ApiResponse, '/task_api_responses', received, qos)
    # 플릿 상태에서 현재 등록된 로봇 이름을 수집합니다. 명단이 비면 관제 도메인과 READY를 확인하세요.
    node.create_subscription(FleetState, '/fleet_states', fleet, 10)
    end = time.monotonic() + 6
    while not pub.get_subscription_count() or (args.action != 'cancel' and not active):
        if time.monotonic() > end:
            raise SystemExit('Check ROS_DOMAIN_ID and wait for READY in fleet.py')
        rclpy.spin_once(node, timeout_sec=0.1)

    # cross 4는 각각 home → goal 순서로 자기 번호의 로봇에 요청합니다.
    if args.action == 'cross':
        requests = [patrol([f'home{i}', f'goal{i}'], f'waffle{i}')
                    for i in range(1, args.robots + 1)]
    elif args.action == 'home':
        requests = [patrol([f'home{i}'], f'waffle{i}') for i in range(1, args.robots + 1)]
    # workload는 로봇 수와 관계없이 목적지 네 곳만 보냅니다. 기체나 예상 비용을 요청에 넣지 않습니다.
    # work/20.py의 solve()는 예측용입니다. 실제 담당자는 tasks.csv의 robot 열에서 확인하세요.
    elif args.action == 'workload':
        # Hold demand constant while changing the number of available robots.
        requests = [patrol([f'goal{i}']) for i in range(1, 5)]
    elif args.action == 'patrol':
        requests = [patrol(args.places, args.robot)]
    else:
        requests = [{'type': 'cancel_task_request', 'task_id': args.task_id}]

    # 집합의 뺄셈으로 직접 지정한 이름 중 현재 플릿에 없는 이름을 찾습니다.
    missing = {req['robot'] for req in requests if 'robot' in req} - active
    if missing:
        raise SystemExit(f'No requests sent. Inactive: {sorted(missing)}')

    # 한 건을 보내고 응답을 받은 후 다음 요청으로 넘어갑니다. 응답 시점에 주행이 끝나 있을 필요는 없습니다.
    for req in requests:
        # 매번 새 ID를 만들고 json.dumps로 요청을 전송할 문자열로 바꿉니다.
        key = 'lesson19_' + uuid.uuid4().hex
        pub.publish(ApiRequest(request_id=key, json_msg=json.dumps(req)))
        # 이 10초는 클라이언트의 응답 제한 시간입니다. 입찰 시간은 core.launch.py의 bidding_time_window입니다.
        # 응답이 끊기면 재전송 전에 웹에서 기존 작업이 접수됐는지 확인하세요.
        end = time.monotonic() + 10
        while key not in responses:
            if time.monotonic() > end:
                raise SystemExit(f'{key}: no response. Check task status before retrying.')
            rclpy.spin_once(node, timeout_sec=0.1)
        response = responses[key]
        if not response.get('success'):
            raise SystemExit(json.dumps(response, ensure_ascii=False))
        # get은 키가 없으면 기본값을 돌려줍니다. 취소할 때는 해당 작업의 booking ID를 확인하세요.
        state = response.get('state', {})
        task = state.get('booking', {}).get('id', req.get('task_id', key))
        print(req['type'], req.get('robot', ''), task, state.get('status', 'accepted'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    # 서브커맨드 이름은 args.action에서 읽습니다. python3 task.py patrol -h로 인자 설명을 확인하세요.
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('cross').add_argument('robots', type=int, choices=range(1, 5))
    commands.add_parser('home').add_argument('robots', type=int, choices=range(1, 5))
    commands.add_parser('workload', help='dispatch the same four tasks for any fleet size')
    patrol_parser = commands.add_parser('patrol')
    # nargs='+'는 목적지를 하나 이상 받습니다. choices에 없는 이름은 전송 전에 거부됩니다.
    patrol_parser.add_argument('places', nargs='+', choices=PLACES)
    patrol_parser.add_argument('--robot', choices=ROBOTS)
    commands.add_parser('cancel').add_argument('task_id')
    args = parser.parse_args()
    rclpy.init(args=[])
    node = rclpy.create_node('waffle_request_' + uuid.uuid4().hex[:8])
    try:
        send(node, args)
    # finally는 오류가 나도 실행되어 ROS 노드를 정리합니다.
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
