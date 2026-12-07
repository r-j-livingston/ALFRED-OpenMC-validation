import openmc
import materials, matplotlib.pyplot as plt

#=== 1. Pins ===
class Pin:
    def __init__(self, materials):
        self.m = materials

    def layers(self):
        # children return [(ourter_r, materials),...] innermost -> outward
        raise NotImplementedError

    def build(self):
        cells, prev = [], None
        for r, mat in self.layers():
            surf = openmc.ZCylinder(r=r)
            region = -surf if prev is None else (+prev & -surf)
            cells.append(openmc.Cell(fill=mat, region=region))
            prev=surf
        cells.append(openmc.Cell(fill=self.m.mat_pb, region=+prev)) # -> Unbounded lead
        return openmc.Universe(cells=cells)

class FuelPin(Pin):
    def __init__(self, materials, central_r=0.100, fuel_r=0.450, gap_r=0.465, cladding_r=0.525):
        super().__init__(materials)
        self.central_r, self.fuel_r, self.gap_r, self.cladding_r = central_r, fuel_r, gap_r, cladding_r
    def layers(self):
        return[(self.central_r,     self.m.mat_he),
               (self.fuel_r,        self.m.mat_mox),
               (self.gap_r,         self.m.mat_he),
               (self.cladding_r,    self.m.mat_aim1)]
    
class DummyPin(Pin):
    def __init__(self, materials, gas_r=0.550, cladding_r=0.600):
        super().__init__(materials)
        self.gas_r, self.cladding_r = gas_r, cladding_r
    def layers(self):
        return [(self.gas_r,        self.m.mat_he),
                (self.cladding_r,   self.m.mat_aim1)]
        
class ControlPin(Pin):
    def __init__(self, materials, control_r=0.800, gap_r=0.850, cladding_r=0.920):
        super().__init__(materials)
        self.control_r, self.gap_r, self.cladding_r = control_r, gap_r, cladding_r
    def layers(self):
        return[(self.control_r,     self.m.mat_b4c),
               (self.gap_r,         self.m.mat_he),
               (self.cladding_r,    self.m.mat_aim1)]

#=== 2. Assemblies ===
class Assembly:
    def __init__(self, materials):
        self.m = materials
    def lattice(self):
        raise NotImplementedError
    def build(self):
        lat     = self.lattice()
        inner   = openmc.model.HexagonalPrism(edge_length=15.60/3**0.5, orientation='y')
        outer   = openmc.model.HexagonalPrism(edge_length=16.30/3**0.5, orientation='y')
        edge    = openmc.model.HexagonalPrism(edge_length=16.70/3**0.5, orientation='y')
        cells = [
            openmc.Cell(fill=lat,               region=-inner),
            openmc.Cell(fill=self.m.mat_aim1,    region=+inner & -outer),
            openmc.Cell(fill=self.m.mat_pb,     region=+outer & -edge),
        ]
        return openmc.Universe(cells=cells)

class FuelAssembly(Assembly):
    def lattice(self):
        fuel    = FuelPin(self.m).build()
        dummy   = DummyPin(self.m).build()
        lead    = openmc.Universe(cells=[openmc.Cell(fill=self.m.mat_pb)])
        lat     = openmc.HexLattice()
        lat.center, lat.pitch, lat.orientation, lat.outer = (0.0, 0.0), (1.360,), 'y', lead
        lat.universes = [[fuel]*36, [fuel]*30, [fuel]*24, [fuel]*18, [fuel]*12, [fuel]*6, [dummy]] 
        return lat

class ControlAssembly(Assembly):
    def lattice(self):
        ctrl = ControlPin(self.m).build()
        lead = openmc.Universe(cells=[openmc.Cell(fill=self.m.mat_pb)])
        ring3 = [lead if i % 3 == 0 else ctrl for i in range(18)]   # 6 corners → lead
        lat = openmc.HexLattice()
        lat.center, lat.pitch, lat.orientation, lat.outer = (0.0, 0.0), (2.240,), 'y', lead
        lat.universes = [ring3, [ctrl]*12, [ctrl]*6, [ctrl]]        # center now FILLED → 31 rods
        return lat

    def build(self):
        lat   = self.lattice()
        bore  = openmc.ZCylinder(r=7.8)
        outer = openmc.model.HexagonalPrism(edge_length=16.30/3**0.5, orientation='y')
        edge  = openmc.model.HexagonalPrism(edge_length=16.70/3**0.5, orientation='y')
        return openmc.Universe(cells=[
            openmc.Cell(fill=lat,             region=-bore),           # 31 B4C + lead, in the circle
            openmc.Cell(fill=self.m.mat_aim1, region=+bore & -outer),  # AIM1 block, circle → 16.30 hex
            openmc.Cell(fill=self.m.mat_pb,   region=+outer & -edge),  # lead gap, 16.30 → 16.70  ← the missing ring
        ])

colors = {
    materials.mat_aim1: (200,  60,  60),   # AIM1  – red     (paper)
    materials.mat_he:   ( 80, 120, 200),   # He    – blue    (paper)
    materials.mat_b4c:  (230, 140,  40),   # B4C   – orange  (paper)
    materials.mat_pb:   (150, 150, 150),   # lead  – gray    (paper)
    materials.mat_mox:  ( 90, 160,  90),   # MOX   – green   (pick your own)
}
"""
if __name__ == "__main__":
    for P in (FuelPin, DummyPin, ControlPin):
        print(P.__name__, P(materials).build())

    #control assembly plot
    ctrl_root = ControlAssembly(materials).build()
    ctrl_root.plot(width=(16,16), pixels=(900, 900), color_by='material', colors=colors); plt.savefig('control_assembly.png')

    #fuel assembly plot
    root = FuelAssembly(materials).build()
    edge = openmc.model.HexagonalPrism(edge_length=16.70/3**0.5, orientation='y', boundary_type='reflective')
    model_root = openmc.Universe(cells=[openmc.Cell(fill=root, region=-edge)])
    model_root.plot(width=(17, 17), pixels=(900 ,900), color_by='material', colors=colors); plt.savefig('fuel_assembly_refactor.png')
"""

fuel_asm = FuelAssembly(materials).build()
ctrl_asm = ControlAssembly(materials).build()
lead_u   = openmc.Universe(cells=[openmc.Cell(fill=materials.mat_pb)])

super_lat = openmc.HexLattice()
super_lat.center = (0.0, 0.0)
super_lat.pitch  = (16.70,) 
super_lat.orientation = 'x'
super_lat.outer  = lead_u
super_lat.universes = [
    [fuel_asm]*12,
    [fuel_asm]*6,
    [ctrl_asm],
]

bound = openmc.model.HexagonalPrism(edge_length=57.85/3**0.5, orientation='x', boundary_type='reflective')
z0 = openmc.ZPlane(z0=-0.5, boundary_type='reflective')
z1 = openmc.ZPlane(z0=+0.5, boundary_type='reflective')
root  = openmc.Universe(cells=[openmc.Cell(fill=super_lat, region=-bound & +z0 & -z1)])
root.plot(width=(80, 80), pixels=(1000, 1000), color_by='material', colors=colors); plt.savefig('super_cell.png')

geom = openmc.Geometry(root); geom.export_to_xml()

R = 33.40

space   = openmc.stats.Box((-R, -R, -0.5), (R, R, 0.5))
source  = openmc.IndependentSource(space=space, constraints={'fissionable': True})

ent = openmc.RegularMesh()
ent.dimension   = (20, 20, 1)
ent.lower_left  = (-R, -R, -0.5)
ent.upper_right = (R, R, 0.5)

settings = openmc.Settings()
settings.run_mode       = 'eigenvalue'
settings.source         = source
settings.entropy_mesh   = ent
settings.inactive       = 150
settings.batches        = 450
settings.particles      = 20000
settings.export_to_xml()

openmc.run()