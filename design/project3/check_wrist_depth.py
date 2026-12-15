"""Read-only check of aligned D435 depth at a selected point on a stationary target."""
import argparse
import math
import time
from statistics import median
from struct import unpack_from

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


def sample_mm(image, x, y):
    """Median of the 5x5 patch, ignoring holes. Reject frames with <80% coverage."""
    if image.encoding != '16UC1':
        raise ValueError(f'Expected 16UC1 depth in mm, got {image.encoding}')
    if not (2 <= x < image.width - 2 and 2 <= y < image.height - 2):
        raise ValueError(f'5x5 window around ({x}, {y}) exceeds {image.width}x{image.height}')
    if image.step < 2 * image.width or len(image.data) < image.height * image.step:
        raise ValueError('Incomplete depth frame')
    fmt = '>5H' if image.is_bigendian else '<5H'
    values = []
    for row in range(y - 2, y + 3):
        patch = unpack_from(fmt, image.data, row * image.step + 2 * (x - 2))
        values.extend(v for v in patch if 0 < v < 65535)
    return median(values) if len(values) >= 20 else None


def report(samples, reference):
    good = [v for v in samples if v is not None]
    print(f'유효 프레임 {len(good)}/{len(samples)}')
    if not good:
        return False
    z = median(good)
    mad = median(abs(v - z) for v in good)
    print(f'깊이 중앙값 {z:.1f} mm, 중앙절대편차 {mad:.1f} mm')
    enough = len(good) >= 0.9 * len(samples) and mad <= 3
    if reference is not None:
        print(f'기준면과의 차이 {z - reference:+.1f} mm')
        enough = enough and abs(z - reference) <= 5
    return enough


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('x', type=int, help='Color pixel column (from left)')
    parser.add_argument('y', type=int, help='Color pixel row (from top)')
    parser.add_argument('--topic', default='/camera/aligned_depth_to_color/image_raw')
    parser.add_argument('--reference-mm', type=float, help='Known optical Z of a flat reference target')
    args = parser.parse_args()
    if args.reference_mm is not None and not (math.isfinite(args.reference_mm) and args.reference_mm > 0):
        parser.error('--reference-mm must be positive and finite')
    samples = []

    def receive(image):
        samples.append(sample_mm(image, args.x, args.y))

    with rclpy.init(args=[]):
        node = rclpy.create_node('check_wrist_depth')
        try:
            node.create_subscription(Image, args.topic, receive, qos_profile_sensor_data)
            end = time.monotonic() + 10
            while len(samples) < 30 and time.monotonic() < end:
                rclpy.spin_once(node, timeout_sec=0.25)
            if len(samples) < 30:
                parser.error(f'{args.topic} 수신 시간 초과 ({len(samples)}/30)')
        except ValueError as error:
            parser.error(str(error))
        finally:
            node.destroy_node()
    if not report(samples, args.reference_mm):
        print('깊이 재확인 필요')
        return 1
    if args.reference_mm is None:
        print('실측 기준값 없이 반복성만 확인했습니다.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
