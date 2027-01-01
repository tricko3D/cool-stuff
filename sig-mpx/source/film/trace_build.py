import ast
import json
import linecache
import pickle
import sys
import time
import types
from pathlib import Path

import numpy as np
from build123d import Compound, Part, Shape, Sketch
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

LINEAR_TOLERANCE = 0.06
ANGULAR_TOLERANCE = 0.22


def triangles(shape):
    wrapped = getattr(shape, "_wrapped", None)
    if wrapped is None:
        return np.empty((0, 3, 3), np.float32)
    BRepMesh_IncrementalMesh(wrapped, LINEAR_TOLERANCE, False, ANGULAR_TOLERANCE, True)
    chunks = []
    explorer = TopExp_Explorer(wrapped, TopAbs_FACE)
    while explorer.More():
        face = TopoDS.Face(explorer.Current())
        location = TopLoc_Location()
        mesh = BRep_Tool.Triangulation_s(face, location)
        if mesh is not None:
            move = location.Transformation()
            points = np.array([(p.X(), p.Y(), p.Z()) for p in (mesh.Node(i + 1).Transformed(move) for i in range(mesh.NbNodes()))])
            index = np.array([mesh.Triangle(i + 1).Get() for i in range(mesh.NbTriangles())]) - 1
            if face.Orientation() == TopAbs_REVERSED:
                index = index[:, ::-1]
            chunks.append(points[index].astype(np.float32))
        explorer.Next()
    return np.concatenate(chunks) if chunks else np.empty((0, 3, 3), np.float32)


def shapes_in(value):
    if isinstance(value, Shape) and isinstance(value, (Part, Sketch, Compound)) or type(value).__name__ in ("Solid", "Face"):
        return [value]
    if isinstance(value, (list, tuple)) and value and all(isinstance(item, Shape) for item in value):
        kept = [item for item in value if type(item).__name__ not in ("Edge", "Vertex", "Wire")]
        return kept if len(kept) == len(value) and type(value).__name__ != "ShapeList" else []
    return []


def statements(path):
    found = {}
    for node in ast.walk(ast.parse(Path(path).read_text())):
        if isinstance(node, ast.stmt) and not isinstance(node, (ast.FunctionDef, ast.For, ast.If, ast.With, ast.ClassDef)):
            names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
            for line in range(node.lineno, node.end_lineno + 1):
                found[line] = (node, names)
    return found


class Recorder:
    def __init__(self, folder):
        self.folder = str(folder)
        self.cache = {}

    def record(self, builder):
        self.states, self.body, self.body_name, self.tools = [], None, None, {}
        self.seen, self.line, self.frame = {}, None, None
        sys.settrace(self.enter)
        try:
            result = builder()
        finally:
            sys.settrace(None)
        self.body, self.tools = [result], {}
        self.emit("return" if self.line is None else self.source(self.line))
        return self.states

    def enter(self, frame, event, argument):
        if self.frame is not None or event != "call" or not frame.f_code.co_filename.startswith(self.folder):
            return None
        if frame.f_code.co_name == "<lambda>" or frame.f_code.co_name.startswith("<"):
            return None
        self.frame, self.path = frame, frame.f_code.co_filename
        if self.path not in self.cache:
            self.cache[self.path] = statements(self.path)
        return self.step

    def step(self, frame, event, argument):
        if event in ("line", "return"):
            if self.line is not None:
                self.compare(frame.f_locals, self.line)
            self.line = frame.f_lineno
        return self.step

    def source(self, line):
        node = self.cache[self.path].get(line, (None,))[0]
        text = ast.unparse(node) if node is not None else linecache.getline(self.path, line)
        return " ".join(text.split())

    def compare(self, variables, line):
        names = self.cache[self.path].get(line, (None, set()))[1]
        for name, value in list(variables.items()):
            shapes = shapes_in(value)
            token = (id(value), len(shapes)) if shapes else None
            if not shapes or self.seen.get(name) == token:
                continue
            self.seen[name] = token
            if self.body is None or name == self.body_name or self.body_name in names:
                self.body, self.body_name, self.tools = shapes, name, {}
            else:
                self.tools[name] = shapes
            self.emit(self.source(line))

    def emit(self, text):
        body = [triangles(shape) for shape in self.body]
        tools = [triangles(shape) for group in self.tools.values() for shape in group]
        empty = [np.empty((0, 3, 3), np.float32)]
        self.states.append({"code": text, "body": np.concatenate(body or empty), "tools": [tool for tool in tools if len(tool)]})


def part_table(path, table):
    tree = ast.parse(path.read_text())
    tree.body = [node for node in tree.body if not (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                                                    and getattr(node.value.func, "id", "").startswith("build_"))]
    module = types.ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(tree, str(path), "exec"), module.__dict__)
    return getattr(module, table)


def main():
    folder, output, module_name, table = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    wanted = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else None
    sys.path.insert(0, str(folder))
    parts = part_table(folder / f"{module_name}.py", table)
    recorder = Recorder(folder)
    output.mkdir(parents=True, exist_ok=True)
    for entry in parts:
        name, builder = entry[0], entry[1]
        if wanted and name not in wanted:
            continue
        begun = time.time()
        states = recorder.record(builder)
        (output / f"{name}.pickle").write_bytes(pickle.dumps(states))
        print(name, len(states), sum(len(s["body"]) for s in states), f"{time.time() - begun:.1f}s", flush=True)


if __name__ == "__main__":
    main()
