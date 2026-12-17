"""산업 작업대와 물체를 OpenUSD로 생성합니다. Python 표준 라이브러리만 사용합니다."""
# python3 factory.py machine --view base --spacing 0.38
# results/machine_base_0.380.usda를 Isaac Sim에서 열고 /World/StudyCamera를 선택하세요.
# 여기서 바꾸는 값은 정적 작업대의 배치입니다. RMF 로봇 사이의 거리와는 별개입니다.
import argparse
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# 현장 이름, 설비 색, 왼쪽부터 놓인 물체의 수업용 명칭
# 공정 키 하나에 (한글 이름, 색상 키, 왼쪽부터 물체 네 개)를 묶습니다. 명령의 machine이 이 키입니다.
SITES = {
    "parcel": ("택배 분류", "orange", ["소형 택배", "완충 봉투", "보냉 상자", "합포장 상자"]),
    "machine": ("기계 가공", "blue", ["단차 축", "플랜지", "풀리", "금속 블록"]),
    "smt": ("전자 조립", "green", ["제어 기판", "릴레이 모듈", "센서 보드", "전원 모듈"]),
    "dairy": ("음료 충전", "cyan", ["우유병", "주스병", "알루미늄 캔", "종이팩"]),
    "pharma": ("의약품 포장", "teal", ["갈색 시약병", "블리스터 팩", "바이알", "약품 상자"]),
    "auto": ("자동차 부품", "yellow", ["휠 허브", "스프링", "오일 필터", "브레이크 디스크"]),
    "battery": ("배터리 조립", "red", ["원통형 셀", "각형 셀", "파우치 셀", "버스바"]),
    "recycle": ("재활용 선별", "lime", ["세제 용기", "음료 캔", "폐지 묶음", "플라스틱 병"]),
}
VIEWS = {"base": "정면", "side": "측면", "dim": "조도 저하", "occlusion": "가림"}
PALETTE = {
    "ink": "202c3a", "steel": "9eaebd", "alu": "d7e1e9", "white": "f1f5f8",
    "gray": "526574", "floor": "66798a", "red": "da3b34", "blue": "2061bc",
    "orange": "ff8126", "teal": "088f87", "cyan": "288dce", "green": "117853",
    "lime": "8bc245", "yellow": "ffc83e", "gold": "c89136", "tan": "bc854d",
    "brown": "7d4224", "dark": "10171e", "ice": "8acddd", "paper": "dcb889"
}


def rgb(color):
    h = PALETTE[color]
    return tuple(round((int(h[i:i+2], 16)/255)**2.2, 5) for i in (0, 2, 4))


# 인자를 생략하면 정면, 중심 간격 0.32 m입니다. 길이는 m 단위로 통일합니다.
def layout(site, view="base", spacing=0.32):
    """단위는 m. 원점은 벨트 가운데, +z는 위쪽입니다."""
    _, accent, _ = SITES[site]
    parts = []
    group = "Station"

    # 함수 안에 정의한 도형 함수가 같은 부품 목록을 채웁니다. w, d, h는 가로, 깊이, 높이입니다.
    def box(x, y, z, w, d, h, color, kind="Cube"):
        parts.append((group, kind, (x, y, z), (w, d, h), color))

    def can(x, y, z, radius, height, color):
        box(x, y, z, radius, radius, height, color, "Cylinder")

    box(0, 0, -.84, 12, 11, .06, "floor")
    for k in range(-4, 5):
        box(k, 0, -.809, .007, 10, .001, "gray")
        box(0, k, -.809, 10, .007, .001, "gray")
    for y in (-.97, 1.02):
        box(0, y, -.808, 8, .05, .002, "yellow")
    for x in (-.89, .89):
        for y in (-.32, .32):
            box(x, y, -.415, .065, .065, .77, "steel")
            box(x, y, -.79, .13, .13, .04, "ink")
    box(0, 0, -.07, 2.6, .68, .13, "ink")
    box(0, 0, -.003, 2.62, .63, .006, "gray" if site != "smt" else "teal")
    for y in (-.351, .351):
        box(0, y, -.064, 2.62, .065, .142, "steel")
        box(0, y, -.046, 2.63, .067, .027, accent)
        for x in range(-8, 9):
            can(x*.15, y, .009, .008, .004, "ink")
    for x in (-.64, -.32, 0, .32, .64):
        box(x, -.267, .001, .008, .055, .002, "white")
    # 후면 설비 및 모니터
    if site in ("parcel", "recycle"):
        for x in (-1.35, -.45, .45, 1.35):
            box(x, 1.12, 0, .048, .47, 1.58, "blue" if site=="parcel" else "lime")
        for j in range(4):
            z = -.61 + j*.37
            box(0, 1.12, z, 2.75, .51, .045, accent)
            for i in range(9):
                x = (i-4)*.30
                h = .14 + (i+j)%3 * .057
                box(x, 1.14, z+.024+h/2, .23, .42, h,
                    ("tan","paper","brown")[i%3] if site=="parcel" else ("blue","yellow","red")[i%3])
                box(x, .924, z+.094, .106, .011, .065, "white")
    elif site in ("machine","auto"):
        for a in (-1,1):
            x = a*.59
            box(x,1.16,-.10,1.16,.73,1.42,"gray")
            box(x,.783,.162,.93,.028,.68,"steel")
            box(x,.754,.219,.796,.027,.367,"dark")
            for i in range(6):
                box(x-.35+.142*i,.735,.219,.017,.015,.366,"gray")
            box(x,.718,-.071,.91,.033,.075,accent)

        for i in range(18):
            box(-1.19+i*.14,0,.001,.008,.61,.002,"ink")
    else:
        for x in (-1.38, 0, 1.38):
            box(x, 1.13, -.185, 1.356, .55, 1.25, "alu")
            box(x, .847, .354, 1.32, .03, .074, accent)
            for i in range(10):
                box(x-.54+i*.052, .844, .185, .018, .025, .12, "gray")
            box(x+.39, .827, .15, .31, .05, .23, "ink")
            box(x+.39, .795, .15, .27, .02, .18, "blue")
            for i in range(4):
                box(x+.34, .78, .195-i*.028, .14-i*.017, .012, .008, "white")
    if site in ("pharma","smt"):
        for i in range(7):
            box(-.93+i*.31,.535,.191,.25,.19,.30,"white" if site=="pharma" else "ink")
            for r in range(5):
                box(-1.02+i*.31+.044*r,.435,.191,.016,.015,.22,accent)
    for x in (-.84, .84):
        box(x, .25, .28, .055, .072, .56, "alu")
        box(x, .23, .31, .08, .115, .14, accent)
        box(x, .166, .31, .063, .015, .09, "dark")
        box(x, .156, .31, .041, .01, .011, "lime")
    if site in ("dairy", "pharma", "smt", "battery"):
        box(0, .27, .515, 1.7, .095, .11, accent)
        for x in (-.48, -.16, .16, .48):
            box(x, .135, .516, .066, .24, .053, "steel")
            can(x, .04, .439, .032, .1, "steel")
            can(x, .04, .378, .012, .043, "ink")
    elif site in ("machine", "auto"):
        for x in (-.64, .16):
            box(x, .467, .162, .38, .16, .13, accent)
            for i in range(5):
                can(x-.135+.064*i, .467, .246, .026, .075, "steel")
    for i in range(3):
        can(.84, .25, .603+.057*i, .033, .052, ["green","yellow","red"][i])
    # 작업대 중앙을 0으로 두고 네 물체를 같은 간격으로 배치합니다. enumerate의 i는 0부터 시작합니다.
    for i, x in enumerate((-1.5*spacing, -.5*spacing, .5*spacing, 1.5*spacing)):
        group = "Part_%02d" % (i+1)
        y = (.047, -.062, .04, -.038)[i]

        def block(w, d, h, c):
            box(x, y, h/2, w, d, h, c)

        def bottle(r, h, c, cap):
            can(x,y,h/2,r,h,c)
            can(x,y,h+.013,r*.7,.026,c)
            can(x,y,h+.039,r*.44,.026,cap)
            can(x,y,h*.48,r+.001,h*.4,"white")
            can(x,y,h*.61,r+.002,h*.061,cap)

        def disc(r, h, bolts):
            can(x,y,h/2,r,h,"steel")
            can(x,y,h+.022,r*.54,.044,"alu")
            can(x,y,h+.045,r*.28,.002,"dark")
            for a in range(bolts):
                angle = 2*math.pi*a/bolts
                can(x+r*.77*math.cos(angle),y+r*.77*math.sin(angle),h+.001,.009,.002,"ink")

        if site == "parcel" or (site == "recycle" and i == 2):
            w,d,h = [(.205,.17,.142),(.24,.21,.034),(.182,.19,.192),(.267,.23,.178)][i]
            block(w,d,h,["tan","paper","white","tan"][i] if site=="parcel" else "paper")
            box(x,y,h+.001,w,.035,.002,"brown" if i!=2 else "blue")
            box(x-.028,y-.023,h+.003,.102,.081,.002,"white")
            for a in range(11):
                box(x-.065+a*.007,y-.026,h+.0045,.002+a%3*.001,.034,.001,"ink")
        # machine의 i는 왼쪽부터 단차 축, 플랜지, 풀리, 금속 블록을 구분합니다.
        elif site == "machine":
            if i == 0:
                for z,r,h in [(.025,.095,.05),(.108,.056,.116),(.19,.032,.048)]:
                    can(x,y,z,r,h,"steel")
            elif i == 1:
                disc(.114,.06,8)
            elif i == 2:
                for a in range(5):
                    can(x,y,.015+a*.03,.105 if a%2==0 else .079,.03,"steel" if a%2==0 else "gray")
                can(x,y,.151,.032,.002,"ink")
            else:
                block(.22,.158,.121,"alu")
                for a in (-.069,.069):
                    for b in (-.036,.036):
                        can(x+a,y+b,.122,.019,.002,"gray")
        elif site == "smt":
            block(.245,.187,.019,"green")
            for j in range(12):
                box(x-.093+j*.017,y-.08,.02,.01,.024,.002,"gold")
            for j in range(i+1):
                box(x-.077+.049*j,y,.051,.042,.067,.064,["ink","blue","dark","red"][i])
                for k in (-1,1):
                    for q in range(4):
                        box(x-.092+.049*j+.01*q,y+k*.041,.023,.005,.021,.008,"alu")
            for j in range(3):
                can(x-.071+.062*j,y+.064,.04,.015,.042,"steel")
            box(x+.09,y+.057,.034,.032,.051,.03,"white")
        elif site == "auto":
            if i in (0,3):
                disc(.115,.118 if i==0 else .032,5 if i==0 else 10)
            elif i == 1:
                for j in range(96):
                    a=j*math.pi/8
                    box(x+.059*math.cos(a),y+.059*math.sin(a),.014+j*.0022,.028,.028,.028,"red","Sphere")
            else:
                can(x,y,.09,.079,.18,"blue")
                can(x,y,.185,.08,.01,"alu")
                can(x,y,.191,.028,.002,"ink")
        elif site == "battery":
            if i==0:
                for a in (-.048,.048):
                    for b in (-.048,.048):
                        can(x+a,y+b,.08,.041,.16,"teal")
                        can(x+a,y+b,.163,.032,.006,"alu")
            elif i==3:
                block(.213,.092,.012,"gold")
                for a in (-.076,.076):
                    can(x+a,y,.013,.018,.002,"brown")
            else:
                h=.177 if i==1 else .045
                block(.18,.124,h,"blue" if i==1 else "steel")
                for a in (-.047,.047):
                    box(x+a,y,h+.009,.035,.036,.018,"red" if a<0 else "ink")
        elif site=="pharma" and i==1:
            block(.207,.148,.014,"alu")
            for a in range(4):
                for b in range(3):
                    can(x-.075+a*.05,y-.05+b*.05,.022,.017,.016,"white")
        elif (site in ("pharma","dairy") and i==3):
            block(.143,.12,.215,"white")
            box(x,y,.076,.145,.122,.075,accent)
            box(x,y,.204,.145,.122,.012,accent)
        elif (site=="recycle" and i==1) or (site=="dairy" and i==2):
            can(x,y,.093,.062,.186,"red")
            can(x,y,.19,.063,.008,"alu")
            can(x,y,.135,.063,.02,"white")
            box(x,y,.195,.018,.042,.003,"gray")
        else:
            bottle(*{"pharma":[(.056,.11,"brown","orange"),None,(.039,.095,"ice","blue")],
                     "dairy":[(.067,.185,"white","blue"),(.071,.204,"orange","green")],
                     "recycle":[(.087,.192,"lime","red"),None,None,(.064,.223,"ice","blue")]}[site][i])
    # occlusion은 물체 앞에 가림판을 추가합니다. 카메라 위치만 바꾸려면 side를 사용하세요.
    if view=="occlusion":
        group = "Divider"
        box(-spacing*.5,-.25,.101,.26,.024,.202,"orange")
        for j in range(4):
            box(-spacing*.5-.095+j*.062,-.264,.165,.028,.005,.044,"ink")
    eye = (1.41,-1.26,.88) if view=="side" else (.42,-1.88,1.05)
    return parts, eye, (0,0,.115)


def export(site, view, path, spacing=.32):
    parts, eye, target = layout(site,view,spacing)
    # 파이썬의 A if 조건 else B 문법으로 조명의 세기를 고릅니다.
    light = 145 if view=="dim" else 950
    rows = ['#usda 1.0','(','    defaultPrim = "World"','    metersPerUnit = 1',
            '    upAxis = "Z"',')','def Xform "World"','{',
            '    def DomeLight "Ambient" {','        float inputs:intensity = %d'%light,'    }']
    dx,dy,dz = (a-b for a,b in zip(eye,target))
    angles = (math.degrees(math.atan2(math.hypot(dx,dy),dz)),0,math.degrees(math.atan2(dx,-dy)))
    rows += ['    def Camera "StudyCamera" {','        float focalLength = 37',
             '        float horizontalAperture = 36','        float verticalAperture = 20.25',
             f'        double3 xformOp:translate = {eye}', f'        float3 xformOp:rotateXYZ = {angles}',
             '        uniform token[] xformOpOrder = ["xformOp:translate","xformOp:rotateXYZ"]','    }']
    for group in dict.fromkeys(p[0] for p in parts):
        rows += [f'    def Xform "{group}"','    {']
        for i,(name,kind,pos,dims,color) in enumerate(parts):
            if name != group:
                continue
            rows += [f'        def {kind} "Shape{i}" (prepend apiSchemas = ["PhysicsCollisionAPI"])','        {']
            if kind == "Cube":
                rows += ['            double size = 1',f'            float3 xformOp:scale = {dims}']
            else:
                rows += [f'            double radius = {dims[0]}']
                if kind=="Cylinder":
                    rows += [f'            double height = {dims[2]}']
            ops = '["xformOp:translate","xformOp:scale"]' if kind=="Cube" else '["xformOp:translate"]'
            rows += [f'            color3f[] primvars:displayColor = [{rgb(color)}]',
                     f'            double3 xformOp:translate = {pos}',f'            uniform token[] xformOpOrder = {ops}','        }']
        rows += ['    }']
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text("\n".join(rows+['}','']),encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site",choices=SITES)
    parser.add_argument("--view",choices=VIEWS,default="base")
    parser.add_argument("--spacing",type=float,default=.32,help="중심 간격(m), 0.30~0.40")
    args = parser.parse_args()
    # 양 끝값을 포함하는 범위 검사입니다. 예를 들어 38 cm는 0.38로 입력합니다.
    if not .30 <= args.spacing <= .40:
        parser.error("간격은 0.30~0.40 m입니다.")
    # :.3f는 소수점 아래 세 자리로 파일명을 만듭니다. 조건이 같으면 같은 경로에 다시 저장합니다.
    output = ROOT / "results" / f"{args.site}_{args.view}_{args.spacing:.3f}.usda"
    export(args.site,args.view,output,args.spacing)
    print(output)
