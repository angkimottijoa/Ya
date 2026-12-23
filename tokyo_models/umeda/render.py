"""render.py umeda.blend out.png cx,cy,cz lx,ly,lz fov width height"""
import bpy,sys,math; from mathutils import Vector
a=sys.argv[1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); s=bpy.context.scene; c=s.camera; P=lambda t:Vector(map(float,t.split(',')))
c.location=P(a[2]); c.rotation_euler=(P(a[3])-P(a[2])).to_track_quat('-Z','Y').to_euler(); c.data.angle=math.radians(float(a[4])); s.render.resolution_x,s.render.resolution_y=int(a[5]),int(a[6]); s.render.filepath=a[1]; bpy.ops.render.render(write_still=True)
