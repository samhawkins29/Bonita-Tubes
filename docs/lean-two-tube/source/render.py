import vtk,numpy as np
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from lean import *
def act(m,c,op=1):
    t=to_trimesh(m); pd=vtk.vtkPolyData(); P=vtk.vtkPoints(); P.SetData(numpy_to_vtk(np.array(t.vertices),deep=1)); pd.SetPoints(P)
    f=np.hstack([np.full((len(t.faces),1),3),t.faces]).astype(np.int64).ravel(); ca=vtk.vtkCellArray(); ca.SetCells(len(t.faces),numpy_to_vtkIdTypeArray(f,deep=1)); pd.SetPolys(ca)
    n=vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.SetFeatureAngle(30); mp=vtk.vtkPolyDataMapper(); mp.SetInputConnection(n.GetOutputPort()); a=vtk.vtkActor(); a.SetMapper(mp); p=a.GetProperty(); p.SetColor(*c); p.SetOpacity(op); p.SetSpecular(.2); return a
body=pair(); X=PITCH/2
cup=lambda z:(Manifold.cylinder(12,60,56,96)+Manifold.cylinder(41,35,35,96)).rotate((90,0,0)).translate((0,PAD_Y0+PAD_T+41.5,z))
def pump(x):
    b=cyl(110,46,z=-55).rotate((90,0,0)).translate((x,0,-88)); o=cyl(18,16,z=-50).translate((x,0,0)); h=cyl(30,12.7,z=-33).translate((x,0,0)); hx=Manifold.cylinder(8,14,14,6).translate((x,0,-8)); i=cyl(20,13,z=0).rotate((90,0,0)).translate((x,-55,-88)); return b+o+i,h,hx
half=Manifold.cube((400,400,900)).translate((-200,-400,-400))
def scene(cut):
    r=vtk.vtkRenderer(); r.SetBackground(.96,.97,.98); f=(lambda m:m-half) if cut else (lambda m:m)
    r.AddActor(act(f(body),(.18,.42,.72)))
    for z in CUP_Z: r.AddActor(act(cup(z),(.15,.15,.17)))
    for s in (-1,1):
        p,h,x=pump(s*X); r.AddActor(act(p,(.9,.9,.88))); r.AddActor(act(h,(.3,.3,.32))); r.AddActor(act(x,(.95,.95,.95))); r.AddActor(act(f(B.insert('M').translate((s*X,0,DZ))),(.91,.45,.23)))
    c=r.GetActiveCamera(); c.SetFocalPoint(0,0,95); c.SetViewUp(0,0,1); c.SetPosition(*((0,-1300,250) if cut else (-700,-950,650))); c.SetViewAngle(23); r.ResetCameraClippingRange(); return r
w=vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetSize(1500,900); w.SetMultiSamples(8)
for i,cut in enumerate((False,True)):
    r=scene(cut); r.SetViewport(i/2,0,(i+1)/2,1); w.AddRenderer(r)
    t=vtk.vtkTextActor(); t.SetInput(('One print holds two baits (print it twice for four)','Cut open: cone, nose insert, flow straightener')[i]); t.GetTextProperty().SetColor(.1,.15,.2); t.GetTextProperty().SetFontSize(22); t.SetPosition(40,20); r.AddViewProp(t)
w.Render(); g=vtk.vtkWindowToImageFilter(); g.SetInput(w); q=vtk.vtkPNGWriter(); q.SetFileName('lean.png'); q.SetInputConnection(g.GetOutputPort()); q.Write()
