"""산업 물체 32종의 USD 조립과 충돌체를 확인합니다. 주행 시험은 run.py에서 실행합니다."""
import traceback
from types import SimpleNamespace

from run import HERE
from isaacsim import SimulationApp

app = SimulationApp({"headless": True, "disable_viewport_updates": True})
try:
    import omni.usd
    from pxr import UsdPhysics
    from station import build, CARGO, SITES, load_type

    rows = []
    for site in SITES:
        for part in range(1, 5):
            args = SimpleNamespace(site=site, part=part, grams=8., scene=HERE/"assets/scene.usda")
            stage, robot, pads = build(args, (-.302, .008))
            kind = load_type(site, part)
            solid = stage.GetPrimAtPath(CARGO+"/Solid")
            assert solid.GetTypeName() == ("Cylinder" if kind == "cylinder" else "Cube")
            assert solid.HasAPI(UsdPhysics.CollisionAPI)
            assert stage.GetPrimAtPath(CARGO).HasAPI(UsdPhysics.RigidBodyAPI)
            assert stage.GetPrimAtPath(CARGO+"/Stock0").IsValid()
            assert all(stage.GetPrimAtPath(path+"/Pad").HasAPI(UsdPhysics.CollisionAPI) for path in pads)
            assert stage.GetPrimAtPath(robot).HasAPI(UsdPhysics.ArticulationRootAPI)
            rows.append((site, part, kind))
            print("SCENE", site, part, kind, flush=True)
            omni.usd.get_context().close_stage()
    print("SCENES OK", len(rows), flush=True)
except BaseException:
    traceback.print_exc()
    app.close(exit_code=2)
    raise
else:
    app.close()
