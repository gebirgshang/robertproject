"""Export the same checked Open CASCADE shapes to STEP and binary glTF."""
import json
import struct
from array import array
from OCP.BRep import BRep_Tool
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorGen

PALETTE={
    "casting": ("446e66",.38,.49), "cover": ("557f74",.38,.44),
    "cap": ("395f58",.48,.41), "steel": ("c1cbd0",.85,.29),
    "gear": ("909fa0",.82,.33), "bearing": ("bdc6c8",.86,.24),
    "rubber": ("242d31",.04,.67), "fastener": ("aab2b0",.86,.32),
    "brass": ("b49658",.76,.36), "glass": ("aa6832",.4,.15),
}


def export_assembly(parts,out):
    doc=TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    shapes=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colors=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    root=shapes.NewShape()
    def label_name(label,name):
        TDataStd_Name.Set_s(label,TCollection_ExtendedString(name))
    label_name(root,"RC-00 | Single-stage cylindrical reducer")
    gltf={"asset":{"version":"2.0","generator":"Open CASCADE / RC-00 reconstruction"},
        "scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"name":"RC-00","children":[]}],
        "meshes":[],"materials":[],"buffers":[],"bufferViews":[],"accessors":[]}
    binary=bytearray()
    linear=lambda c: c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    rgb={}
    for name,(color,metal,rough) in PALETTE.items():
        rgb[name]=[int(color[i:i+2],16)/255 for i in (0,2,4)]
        gltf["materials"].append({"name":name,"pbrMetallicRoughness":{
            "baseColorFactor":[*map(linear,rgb[name]),1],"metallicFactor":metal,"roughnessFactor":rough}})

    def accessor(data,kind,component,target,bounds=None):
        while len(binary)%4: binary.append(0)
        view={"buffer":0,"byteOffset":len(binary),"byteLength":len(data)*data.itemsize,"target":target}
        binary.extend(data.tobytes())
        acc={"bufferView":len(gltf["bufferViews"]),"componentType":component,"type":kind,
             "count":len(data)//(3 if kind=="VEC3" else 1)}
        if bounds: acc.update(min=bounds[0],max=bounds[1])
        gltf["bufferViews"].append(view)
        gltf["accessors"].append(acc)
        return len(gltf["accessors"])-1

    for p in parts:
        shape=p["shape"]
        name=f'{p["pos"]:02d} - {p["name"]}'
        mat=p["material"]
        definition=shapes.AddShape(shape,False)
        label_name(definition,name)
        colors.SetColor(definition,Quantity_Color(*rgb[mat],Quantity_TOC_sRGB),XCAFDoc_ColorGen)
        occurrence=shapes.AddComponent(root,definition,TopLoc_Location())
        label_name(occurrence,name)
        BRepMesh_IncrementalMesh(shape,.18,False,.16,True)
        vertices,normals,indices=array("f"),array("f"),array("I")
        faces=TopExp_Explorer(shape,TopAbs_FACE)
        while faces.More():
            face=TopoDS.Face(faces.Current())
            loc=TopLoc_Location()
            tri=BRep_Tool.Triangulation_s(face,loc)
            if tri:
                BRepLib_ToolTriangulatedShape.ComputeNormals_s(face,tri)
                tr=loc.Transformation()
                reverse=face.Orientation()==TopAbs_REVERSED
                sign=-1 if reverse else 1
                offset=len(vertices)//3-1
                for i in range(1,tri.NbNodes()+1):
                    v=tri.Node(i).Transformed(tr)
                    n=tri.Normal(i).Transformed(tr)
                    vertices.extend((v.X()*.001,v.Z()*.001,-v.Y()*.001))
                    normals.extend((sign*n.X(),sign*n.Z(),-sign*n.Y()))
                for i in range(1,tri.NbTriangles()+1):
                    a,b,c=tri.Triangle(i).Get()
                    if reverse: b,c=c,b
                    indices.extend((a+offset,b+offset,c+offset))
            faces.Next()
        if not indices:
            raise ValueError(f"No triangles for {name}")
        bounds=[[f(vertices[i::3]) for i in range(3)] for f in (min,max)]
        pos=accessor(vertices,"VEC3",5126,34962,bounds)
        norm=accessor(normals,"VEC3",5126,34962)
        idx=accessor(indices,"SCALAR",5125,34963)
        mesh={"name":name,"primitives":[{"attributes":{"POSITION":pos,"NORMAL":norm},
            "indices":idx,"material":list(PALETTE).index(mat)}]}
        x,y,z=p["explode"]
        node={"name":name,"mesh":len(gltf["meshes"]),"extras":{"positionNumber":p["pos"],
            "label":p["name"],"category":p["category"],"explode":[x,z,-y]}}
        gltf["nodes"][0]["children"].append(len(gltf["nodes"]))
        gltf["meshes"].append(mesh)
        gltf["nodes"].append(node)
    shapes.UpdateAssemblies()
    writer=STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    writer.Transfer(doc,STEPControl_AsIs)
    if writer.Write(str(out/"RC-00.step"))!=IFSelect_RetDone:
        raise RuntimeError("STEP export failed")
    gltf["buffers"]=[{"byteLength":len(binary)}]
    header=json.dumps(gltf,separators=(",",":")).encode()
    header+=b" "*(-len(header)%4)
    binary.extend(b"\0"*(-len(binary)%4))
    total=28+len(header)+len(binary)
    (out/"RC-00.glb").write_bytes(struct.pack("<4sII",b"glTF",2,total)+
        struct.pack("<I4s",len(header),b"JSON")+header+
        struct.pack("<I4s",len(binary),b"BIN\0")+binary)
    print(f"Exported {len(parts)} named components ({len(binary):,} bytes of meshes).",flush=True)

