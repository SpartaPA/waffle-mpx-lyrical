#!/bin/sh
# The pinned upstream demo exposes only the server URLs at runtime. Customize
# its example workspace in the disposable container, never the original image.
# 대시보드 컨테이너가 시작할 때 실행됩니다. 호스트 터미널에서 직접 실행하지 마세요.
set -eu
cd /opt/dashboard/assets
# 아래 JS 구분자 안은 Node.js 코드입니다. 빌드된 파일을 찾아 패널 위치와 표시 크기, 작업 메뉴를 조정합니다.
# panel의 x, y는 시작 위치, w, h는 패널의 너비와 높이입니다. 화면의 표시 크기는 RMF 차체 설정과 별개입니다.
node <<'JS'
const fs = require('node:fs');
const files = fs.readdirSync('.');
const index = files.find(name => /^index-.*\.js$/.test(name) &&
  fs.readFileSync(name, 'utf8').includes('defaultMapLevel:"L1"'));
const map = files.find(name => /^map-.*\.js$/.test(name) &&
  fs.readFileSync(name, 'utf8').includes('onRobotClick:'));
const source = fs.readFileSync(index, 'utf8');
if (source.includes('defaultRobotZoom:20,defaultZoom:6}')) {
  // Registry order in the pinned rmf-dashboard-framework examples/demo/main.tsx:
  // map, doors, lifts, robots, robotMutexGroups, tasks.
  const registry = source.match(/defaultRobotZoom:20,defaultZoom:6\}\),\w+=\[(\w+(?:,\w+){5})\]/);
  if (!registry) throw Error('Unexpected Open-RMF demo layout');
  const [floor, , , robots, mutex, tasks] = registry[1].split(',');
  function panel(app, x, y, w, h) {
    return '{layout:{x:'+x+',y:'+y+',w:'+w+',h:'+h+'},microApp:'+app+'}';
  }
  const overview = [
    panel(robots, 0, 0, 6, 2), panel(mutex, 0, 2, 6, 2),
    panel(floor, 6, 0, 6, 4)
  ].join(',');
  const dashboard = source
    .replace('defaultRobotZoom:20,defaultZoom:6}', 'defaultRobotZoom:100,defaultZoom:Math.min(96,window.innerWidth/20)}')
    .replace(/allowedTasks:\[\{taskDefinitionId:"patrol"\}[^\]]*\]/, 'allowedTasks:[{taskDefinitionId:"patrol"}]')
    .replace(/\[\{layout:\{x:0,y:0,w:7,h:4\},microApp:\w+\},[^\]]+\]/, '['+overview+']')
    .replace('{x:0,y:0,w:12,h:6},microApp', '{x:0,y:0,w:12,h:4},microApp')
    .replace('{x:8,y:0,w:5,h:8},microApp', '{x:7,y:0,w:5,h:4},microApp');
  fs.writeFileSync(index, dashboard);
  // The upstream CircleShape uses a 0.7m marker. Match the lesson profile.
  const layer = fs.readFileSync(map, 'utf8').replace(
    /onRobotClick:\w+,robot:\w+,segment:\w+,onPointerOver:.{0,220}?args:\[\.7,/,
    marker => marker.replaceAll('.7', '.32'));
  fs.writeFileSync(map, layer);
}
JS
# 화면 구성을 마친 뒤 원래 대시보드의 시작 명령을 실행합니다.
exec /usr/local/bin/docker-entrypoint.sh
