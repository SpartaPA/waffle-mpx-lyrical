"""05-03 ROS 좌표와 3D 화면 매핑

이 화면은 오른쪽이 +X, 위가 +Y, 앞이 −Z입니다. ROS에서 [전방, 왼쪽, 위쪽] 순서로 받은 위치를 화면의 [X,Y,Z]로 바꾸세요.
"""

def solve(ros):
    forward, left, up = ros
    # TODO 위치 벡터를 화면 기준으로 다시 조립하세요.
    return [forward, left, up]
