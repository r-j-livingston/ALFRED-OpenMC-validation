import openmc
import matplotlib.pyplot as plt
from states import STATES
import materials

# === 0. State
state = 'hot'                      #'hot' or 'cold', sets the reactor temperature state
s = STATES[state]
mats = materials.build_materials(state)

#=== 1. Pins ===
class Pin:
    def __init__(self, mats):
        self.m = mats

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
    def __init__(self, mats, central_r=s['central_r'], fuel_r=s['fuel_r'], cladding_r=s['cladding_r'], gap_r=s['gap_r']):
        super().__init__(mats)
        self.central_r, self.fuel_r, self.gap_r, self.cladding_r = central_r, fuel_r, gap_r, cladding_r
    def layers(self):
        return[(self.central_r,     self.m.mat_he),
               (self.fuel_r,        self.m.mat_mox),
               (self.gap_r,         self.m.mat_he),
               (self.cladding_r,    self.m.mat_aim1)]
    
class DummyPin(Pin):
    def __init__(self, mats, inner_r=s['d_central_r'], outer_r=s['d_cladding_r']):
        super().__init__(mats)
        self.gas_r, self.cladding_r = inner_r, outer_r
    def layers(self):
        return [(self.gas_r,        self.m.mat_he),
                (self.cladding_r,   self.m.mat_aim1)]
        
class ControlPin(Pin):
    def __init__(self, mats, control_r=s['ctrl_pellet_r'], gap_r=s['ctrl_gap_r'], cladding_r=s['ctrl_clad_r']):
        super().__init__(mats)
        self.control_r, self.gap_r, self.cladding_r = control_r, gap_r, cladding_r
    def layers(self):
        return[(self.control_r,     self.m.mat_b4c),
               (self.gap_r,         self.m.mat_he),
               (self.cladding_r,    self.m.mat_aim1)]

#=== 2. Assemblies ===
class Assembly:
    def __init__(self, mats):
        self.m = mats
    def lattice(self):
        raise NotImplementedError
    def build(self):
        lat     = self.lattice()
        inner_hex   = openmc.model.HexagonalPrism(s['wrapper_i']/3**0.5, orientation='y')
        outer_hex = openmc.model.HexagonalPrism(edge_length=s['wrapper_o']/3**0.5, orientation='y')
        bound_hex = openmc.model.HexagonalPrism(edge_length=s['SA_pitch']/3**0.5, orientation='y')
        cells = [
            openmc.Cell(fill=lat,               region=-inner_hex),
            openmc.Cell(fill=self.m.mat_aim1,    region=+inner_hex & -outer_hex),
            openmc.Cell(fill=self.m.mat_pb,     region=+outer_hex & -bound_hex),
        ]
        return openmc.Universe(cells=cells)

class FuelAssembly(Assembly):
    def lattice(self):
        fuel    = FuelPin(self.m).build()
        dummy   = DummyPin(self.m).build()
        lead    = openmc.Universe(cells=[openmc.Cell(fill=self.m.mat_pb)])
        lat     = openmc.HexLattice()
        lat.center, lat.pitch, lat.orientation, lat.outer = (0.0, 0.0), (s['p_pitch'],), 'y', lead
        lat.universes = [[fuel]*36, [fuel]*30, [fuel]*24, [fuel]*18, [fuel]*12, [fuel]*6, [dummy]] 
        return lat

class ControlAssembly(Assembly):
    def lattice(self):
        ctrl = ControlPin(self.m).build()
        lead = openmc.Universe(cells=[openmc.Cell(fill=self.m.mat_pb)])
        ring3 = [lead if i % 3 == 0 else ctrl for i in range(18)]   # 6 corners → lead
        lat = openmc.HexLattice()
        lat.center, lat.pitch, lat.orientation, lat.outer = (0.0, 0.0), (s['ctrl_pitch'],), 'y', lead
        lat.universes = [ring3, [ctrl]*12, [ctrl]*6, [ctrl]]        # center now FILLED → 31 rods
        return lat

    def build(self):
        lat   = self.lattice()
        bore  = openmc.ZCylinder(r=s['bore'])
        outer = openmc.model.HexagonalPrism(edge_length=s['wrapper_o']/3**0.5, orientation='y')
        edge  = openmc.model.HexagonalPrism(edge_length=s['SA_pitch']/3**0.5, orientation='y')

        return openmc.Universe(cells=[
            openmc.Cell(fill=lat,             region=-bore),           # 31 B4C + lead, in the circle
            openmc.Cell(fill=self.m.mat_aim1, region=+bore & -outer),  # AIM1 block, circle → 16.30 hex
            openmc.Cell(fill=self.m.mat_pb,   region=+outer & -edge),  # lead gap, 16.30 → 16.70  ← the missing ring
        ])

colors = {
    mats.mat_aim1: (200,  60,  60),   # AIM1  – red     (paper)
    mats.mat_he:   ( 80, 120, 200),   # He    – blue    (paper)
    mats.mat_b4c:  (230, 140,  40),   # B4C   – orange  (paper)
    mats.mat_pb:   (150, 150, 150),   # lead  – gray    (paper)
    mats.mat_mox:  ( 90, 160,  90),   # MOX   – green   (pick your own)
}
"""
if __name__ == "__main__":
    for P in (FuelPin, DummyPin, ControlPin):
        print(P.__name__, P(mats).build())

    #control assembly plot
    ctrl_root = ControlAssembly(mats).build()
    ctrl_root.plot(width=(16,16), pixels=(900, 900), color_by='material', colors=colors); plt.savefig('control_assembly.png')

    #fuel assembly plot
    root = FuelAssembly(mats).build()
    edge = openmc.model.HexagonalPrism(edge_length=16.70/3**0.5, orientation='y', boundary_type='reflective')
    model_root = openmc.Universe(cells=[openmc.Cell(fill=root, region=-edge)])
    model_root.plot(width=(17, 17), pixels=(900 ,900), color_by='material', colors=colors); plt.savefig('fuel_assembly_refactor.png')
"""

fuel_asm = FuelAssembly(mats).build()
ctrl_asm = ControlAssembly(mats).build()
lead_u   = openmc.Universe(cells=[openmc.Cell(fill=mats.mat_pb)])

super_lat = openmc.HexLattice()
super_lat.center = (0.0, 0.0)
super_lat.pitch  = (s['SA_pitch'],) 
super_lat.orientation = 'x'
super_lat.outer  = lead_u
super_lat.universes = [
    [fuel_asm]*12,
    [fuel_asm]*6,
    [ctrl_asm],
]

bound = openmc.model.HexagonalPrism(edge_length=s['bound']/3**0.5, orientation='x', boundary_type='reflective')
z0 = openmc.ZPlane(z0=-0.5, boundary_type='reflective')
z1 = openmc.ZPlane(z0=+0.5, boundary_type='reflective')
root  = openmc.Universe(cells=[openmc.Cell(fill=super_lat, region=-bound & +z0 & -z1)])
root.plot(width=(80, 80), pixels=(1000, 1000), color_by='material', colors=colors); plt.savefig('super_cell.png')

geom = openmc.Geometry(root); geom.export_to_xml()

R = s['bound']/3**0.5

space   = openmc.stats.Box((-R, -R, -0.5), (R, R, 0.5))
source  = openmc.IndependentSource(space=space, constraints={'fissionable': True})

ent = openmc.RegularMesh()
ent.dimension   = (20, 20, 1)
ent.lower_left  = (-R, -R, -0.5)
ent.upper_right = (R, R, 0.5)

settings = openmc.Settings()
settings.temperature = {'method': 'interpolation'}
settings.run_mode       = 'eigenvalue'
settings.source         = source
settings.entropy_mesh   = ent
settings.inactive       = 150
settings.batches        = 350
settings.particles      = 20000
settings.export_to_xml()

openmc.run()
