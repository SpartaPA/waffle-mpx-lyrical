"""Local classroom session. The demo dashboard uses Open-RMF's stub login."""

# Compose가 컨테이너에 연결해 주는 설정 파일입니다. Python에서 별도 서버로 실행할 필요가 없습니다.
from api_server.default_config import config

# update는 지정한 설정값만 갱신합니다. API 서버는 현재 컴퓨터의 8000번 포트에서 대기합니다.
config.update(
    host='127.0.0.1',
    port=8000,
    public_url='http://localhost:8000',
    cache_directory='/ws/run/cache',
    # 실습 DB는 메모리에 있어 서버를 종료하면 사라집니다. 회차 비교에는 runs 폴더의 CSV를 쓰세요.
    db_url='sqlite://:memory:',
    ros_args=['-p', 'use_sim_time:=false'],
    timezone='Asia/Seoul',
)
