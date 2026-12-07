import openmc
from states import STATES
import materials

# === 0. State
state = 'hot'                      #'hot' or 'cold', sets the reactor temperature state
s = STATES[state]
mats = materials.build_materials(state)

class FuelPin:
    def __init__(self, mats, central_r=s['central_r'], fuel_r=s['fuel_r'], cladding_r=s['cladding_r'], gap_r=s['gap_r']):
        #--- stash of information for the pin to self build
        self.m          = mats
        self.central_r  = central_r
        self.fuel_r     = fuel_r
        self.cladding_r = cladding_r
        self.gap_r      = gap_r

    def build(self):
        # === 1. Geometry ===
        center_gap_r    = openmc.ZCylinder(r=self.central_r)   
        fuel_outer_r    = openmc.ZCylinder(r=self.fuel_r)
        fuel_gap_r      = openmc.ZCylinder(r=self.gap_r)
        cladding_out_r  = openmc.ZCylinder(r=self.cladding_r)

        # === 2. Regions ===
        center_region   = -center_gap_r
        fuel_region     = +center_gap_r & -fuel_outer_r
        gap_region      = +fuel_outer_r & -fuel_gap_r
        clad_region     = +fuel_gap_r & -cladding_out_r
        lead_region     = +cladding_out_r

        #=== 3. Cells ===
        center_cell = openmc.Cell(fill=self.m.mat_he, region=center_region)
        fuel_cell   = openmc.Cell(fill=self.m.mat_mox, region=fuel_region)
        gap_cell    = openmc.Cell(fill=self.m.mat_he, region=gap_region)
        clad_cell   = openmc.Cell(fill=self.m.mat_aim1, region=clad_region)
        lead_cell   = openmc.Cell(fill=self.m.mat_pb, region=lead_region)

        #=== 5. Universe === 
        root_universe = openmc.Universe(cells=(center_cell, fuel_cell, gap_cell, clad_cell, lead_cell))

        return root_universe

class DummyPin:
    def __init__(self, mats, inner_r=s['d_central_r'], outer_r=s['d_cladding_r']):
        self.m          = mats
        self.inner_r    = inner_r
        self.outer_r    = outer_r

    def build(self):
        # === 1. Geometry ===
        cladding_i_r = openmc.ZCylinder(r=self.inner_r)
        cladding_o_r = openmc.ZCylinder(r=self.outer_r)
        
        # === 2. Regions ===
        center_region   = -cladding_i_r
        clad_region     = +cladding_i_r & -cladding_o_r
        lead_region     = +cladding_o_r

        #=== 3. Cells ===
        center_cell     = openmc.Cell(fill=self.m.mat_he, region=center_region)
        clad_cell   = openmc.Cell(fill=self.m.mat_aim1, region=clad_region)
        lead_cell     = openmc.Cell(fill=self.m.mat_pb, region=lead_region)
        #=== 5. Universe === 
        root_universe = openmc.Universe(cells=(center_cell, clad_cell, lead_cell))
        
        return root_universe

class Assembly:
    def __init__(self, mats):
        self.m = mats

    def build(self):
        fuel_u  = FuelPin(self.m).build()
        dummy_u = DummyPin(self.m).build()
        lead_u  = openmc.Universe(cells=[openmc.Cell(fill=self.m.mat_pb)])

        #=== 1. Lattice Universe
        lat = openmc.HexLattice()
        lat.center  = (0.0, 0.0)
        lat.pitch   = (s['p_pitch'],)
        lat.orientation = 'y'
        lat.outer   = lead_u

        lat.universes = [
            [fuel_u]*36,
            [fuel_u]*30,
            [fuel_u]*24,
            [fuel_u]*18,
            [fuel_u]*12,
            [fuel_u]*6,
            [dummy_u],
        ]
        #=== 2. Bounding Root
        # inner_hex: now an internal interface — drop boundary_type
        inner_hex = openmc.model.HexagonalPrism(edge_length=s['wrapper_i']/3**0.5, orientation='y')
        outer_hex = openmc.model.HexagonalPrism(edge_length=s['wrapper_o']/3**0.5, orientation='y')
        bound_hex = openmc.model.HexagonalPrism(edge_length=s['SA_pitch']/3**0.5, orientation='y',
                                                boundary_type='reflective')

        z0 = openmc.ZPlane(z0=-0.5, boundary_type='reflective')
        z1 = openmc.ZPlane(z0=+0.5, boundary_type='reflective')
        lat_cell  = openmc.Cell(fill=lat,             region=-inner_hex & +z0 & -z1)
        wrap_cell = openmc.Cell(fill=self.m.mat_aim1, region=+inner_hex & -outer_hex & +z0 & -z1)
        gap_cell  = openmc.Cell(fill=self.m.mat_pb,   region=+outer_hex & -bound_hex & +z0 & -z1)

        root = openmc.Universe(cells=[lat_cell, wrap_cell, gap_cell])
        return root

if __name__ == "__main__":
    root = Assembly(mats).build()
    geom = openmc.Geometry(root)
    geom.export_to_xml()

    src = openmc.IndependentSource(
        space=openmc.stats.Box((-9, -9, -0.5), (9, 9, 0.5)),
        constraints={'fissionable': True},
        energy=openmc.stats.Watt())
    settings = openmc.Settings()
    settings.temperature = {'method': 'interpolation'}
    settings.source = [src]
    settings.batches   = 250
    settings.inactive  = 100        
    settings.particles = 20000      

    ent = openmc.RegularMesh()
    ent.lower_left  = (-10, -10, -0.5)
    ent.upper_right = ( 10,  10,  0.5)
    ent.dimension   = (10, 10, 1)
    settings.entropy_mesh  = ent     
    settings.export_to_xml()

    openmc.run()