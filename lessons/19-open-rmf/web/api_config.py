"""Local classroom session. The demo dashboard uses Open-RMF's stub login."""

from api_server.default_config import config

config.update(
    host='127.0.0.1',
    port=8000,
    public_url='http://localhost:8000',
    cache_directory='/ws/run/cache',
    db_url='sqlite://:memory:',
    ros_args=['-p', 'use_sim_time:=false'],
    timezone='Asia/Seoul',
)
