"""In-memory controls. Run with python -B -m unittest -v test_validate_iris."""
import io
import json
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

import validate_iris as v


class IndependentEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original,cls.control = [v.read_file(v.BASE/k/"A09.png",control=k) for k in v.A09]
        cls.ref = cls.control[0]
        # Synthetic control only. The production alpha analysis reads actual alpha.
        cls.cutout = cls.ref[2].convert("RGBA")
        cls.cutout.putalpha(cls.ref[1])
        cls.synthetic = v.analyse(cls.cutout,"alpha",v.GRID)

    def test_pinned_control_and_face(self):
        comp = v.compare(self.original[0],self.ref,paired=True)
        self.assertFalse(comp["review"])
        self.assertGreater(comp["auburn_layout_iou"],.8)
        self.assertGreater(comp["skin_layout_iou"],.8)
        self.assertGreater(comp["canvas_bands"]["lower"]["silhouette_iou"],.96)
        self.assertGreater(min(self.ref[0]["head"]["eye_green_pixels_left_right"]),6)
        self.assertTrue(.90 < self.ref[0]["shape"]["height"] < .93)
        self.assertEqual(self.ref[1].getpixel((190,439)),0)  # Open gap between legs.
        with self.assertRaisesRegex(ValueError,"differs from the inspected control"):
            v.read_file(v.BASE/"sources"/"A09.png",control="upscaled")

    def test_alpha_independent_of_filename_and_hidden_rgb(self):
        self.assertFalse(self.synthetic[0]["failures"])
        opaque = self.cutout.convert("RGB")
        wrong = v.analyse(opaque,"alpha")[0]
        self.assertIn("unexpected_dimensions",wrong["failures"])
        self.assertIn("no_fully_clear_background",wrong["failures"])
        self.assertIn("arch_has_transparency",v.analyse(self.cutout,"arch",v.GRID)[0]["failures"])
        flat = Image.new("RGBA",v.GRID,(12,255,45,0))
        self.assertIn("no_solid_subject",v.analyse(flat,"alpha",v.GRID)[0]["failures"])
        flat.paste(self.cutout,(0,0),self.ref[1])
        self.assertAlmostEqual(v.compare(self.synthetic,v.analyse(flat,"alpha",v.GRID))["auburn_layout_iou"],1.)

    def test_intrusion_and_edge(self):
        sample = self.cutout.copy()
        ImageDraw.Draw(sample).rectangle((0,70,28,102),fill=(200,160,145,255))
        proof = v.analyse(sample,"alpha",v.GRID)[0]
        self.assertIn("disconnected_matte",proof["review"])
        self.assertIn("opaque_pixels_on_frame",proof["review"])

    def test_changed_head_and_pose(self):
        no_head = self.cutout.copy()
        ImageDraw.Draw(no_head).rectangle((0,0,v.W,121),fill=(22,21,80,0))
        altered = v.analyse(no_head,"alpha",v.GRID)
        self.assertIn("unresolved_head",altered[0]["review"])
        self.assertIn("vertical_framing",v.compare(self.ref,altered)["review"])
        pose = self.cutout.copy()
        ImageDraw.Draw(pose).rectangle((56,140,156,181),fill=(52,126,136,255))
        diff = v.compare(self.synthetic,v.analyse(pose,"alpha",v.GRID),paired=True)
        self.assertGreater(diff["auburn_layout_iou"],.98)
        self.assertLess(diff["canvas_bands"]["upper"]["silhouette_iou"],.9)

    def test_report_complete_missing_and_corrupt(self):
        rendered = io.BytesIO()
        docs = {}
        def capture(path,content,**kwargs):
            docs[path.name] = content
        def fake_load(path,*args,**kwargs):
            if "P02" in path.name:
                raise FileNotFoundError
            if "P03" in path.name:
                raise ValueError
            if "alpha" in path.name:
                return self.synthetic,self.control[1]
            if path.parent.name=="sources":
                return self.original
            return self.control
        save = Image.Image.save
        def capture_panel(img,filename):
            save(img,rendered,format="PNG")
        with patch.object(v,"read_file",fake_load), patch.object(v.Path,"mkdir"), \
             patch.object(v.Path,"write_text",capture), patch.object(Image.Image,"save",capture_panel), \
             patch("builtins.print"):
            self.assertEqual(v.run(3),2)
        data = json.loads(docs["measurements.json"])
        self.assertEqual(data["measured_pairs"],1)
        self.assertEqual(data["unavailable_files"],4)
        self.assertIn("[P01](P01.png)",docs["Review.md"])
        self.assertEqual(Image.open(rendered).size,(1630,1088))


if __name__ == "__main__":
    unittest.main()
