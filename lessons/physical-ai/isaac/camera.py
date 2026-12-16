"""Show the operating area and optionally record actual RTX camera frames."""
import os
import shutil
import subprocess

import numpy as np
from PIL import Image
from pxr import Gf, UsdGeom


class Camera:
    def __init__(self, stage, args):
        self.args = args
        self.cam = UsdGeom.Camera.Define(stage, "/World/Lab/Observer")
        self.cam.CreateClippingRangeAttr(Gf.Vec2f(.005, 10.))
        self.cam.CreateHorizontalApertureAttr(36.)
        self.cam.CreateVerticalApertureAttr(20.25)
        self.cam.CreateFocalLengthAttr(32.)
        self.transform = self.cam.AddTransformOp()
        self.shot = None
        self.frame = 0
        self.view("wide")
        path = str(self.cam.GetPath())
        if args.show:
            from omni.kit.viewport.utility import get_active_viewport
            get_active_viewport().camera_path = path
        if args.record:
            import omni.replicator.core as rep
            self.product = rep.create.render_product(path, (960, 540))
            self.rgb = rep.AnnotatorRegistry.get_annotator("rgb")
            self.rgb.attach(self.product)
            self.frames = args.out / "frames"
            self.frames.mkdir()

    def view(self, shot):
        if self.shot == shot:
            return
        self.shot = shot
        if shot == "wide":
            x = -.5*self.args.distance
            eye, at = (x+.37, -1.12, .59), (x, 0., .14)
        else:
            x = .215 if shot == "pick" else .218-self.args.distance
            z = .085 if shot == "pick" else .05
            eye, at = (x+.196, -.22, z+.081), (x-.018, -.012, z)
        matrix = Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*at), Gf.Vec3d.ZAxis())
        self.transform.Set(matrix.GetInverse())

    def capture(self, row):
        phase = row["phase"]
        self.view("wide" if phase == "drive" or (phase == "pick" and row["step"] < 8) else phase)
        if not self.args.record or row["t_s"] + 1e-6 < (self.frame+1)/12:
            return
        data = np.asarray(self.rgb.get_data())
        if data.shape[:2] != (540, 960):
            raise RuntimeError("카메라 프레임이 없습니다.")
        Image.fromarray(data[:, :, :3]).save(self.frames/f"{self.frame:05d}.jpg", quality=94)
        self.frame += 1

    def finish(self):
        if not self.args.record:
            return
        self.rgb.detach()
        self.product.destroy()
        env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "PYTHONPATH")}
        subprocess.run(["ffmpeg", "-loglevel", "error", "-framerate", "12", "-i",
                        str(self.frames/"%05d.jpg"), "-vcodec", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "17", "-movflags", "+faststart", str(self.args.out/"run.mp4")],
                       check=True, env=env)
        shutil.rmtree(self.frames)
