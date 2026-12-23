"""python3 render.py <file.blend> <out.png> x,y,z tx,ty,tz fov_deg WxH [samples]   (fov = vertical; 'photo:x,y,z,yaw,pitch,roll,f' as camera uses a fitted photograph)"""
import bpy, sys, math
from mathutils import Vector, Matrix
f, out, cam, look, fov, size = sys.argv[1:7]; n = int(sys.argv[7]) if len(sys.argv) > 7 else 48
bpy.ops.wm.open_mainfile(filepath=f); sc = bpy.context.scene; W, H = map(int, size.split('x'))
c = bpy.data.cameras.new('Cam'); o = bpy.data.objects.new('Cam', c); sc.collection.objects.link(o); sc.camera = o; c.clip_end = 5000; c.sensor_fit = 'VERTICAL'; c.sensor_height = 24
if cam.startswith('photo:'):
    x, y, z, a, b, r, fl = map(float, cam[6:].split(',')); d = Vector((math.cos(a)*math.cos(b), math.sin(a)*math.cos(b), math.sin(b))); c.lens = 24*fl/float(look); o.location = (x, y, z)
    o.rotation_euler = (d.to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(-r, 3, 'Z')).to_euler()
else:
    p = Vector(map(float, cam.split(','))); o.location = p; o.rotation_euler = (Vector(map(float, look.split(',')))-p).to_track_quat('-Z', 'Y').to_euler(); c.angle_y = math.radians(float(fov))
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.cycles.samples = n; sc.cycles.use_denoising = True; sc.render.filepath = out; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
