import openmc

class FuelPin:
    def __init__(self, materials, central_r=0.100, fuel_r=0.450, cladding_r=0.525, gap_r=0.465):
        #--- stash of information for the pin to self build
        self.m          = materials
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
        lead_region    = +cladding_out_r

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
    def __init__(self, materials, inner_r=0.550, outer_r=0.600):
        self.m          = materials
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
    def __init__(self, materials):
        self.m = materials

    def build(self):
        fuel_u  = FuelPin(self.m).build()
        dummy_u = DummyPin(self.m).build()
        lead_u  = openmc.Universe(cells=[openmc.Cell(fill=self.m.mat_pb)])

        #=== 1. Lattice Universe
        lat = openmc.HexLattice()
        lat.center  = (0.0, 0.0)
        lat.pitch   = (1.360,)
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
        inner_hex = openmc.model.HexagonalPrism(edge_length=15.60/3**0.5, orientation='y')
        outer_hex = openmc.model.HexagonalPrism(edge_length=16.30/3**0.5, orientation='y')
        bound_hex = openmc.model.HexagonalPrism(edge_length=16.70/3**0.5, orientation='y',
                                                boundary_type='reflective')

        lat_cell  = openmc.Cell(fill=lat,            region=-inner_hex)                 # pin lattice
        wrap_cell = openmc.Cell(fill=self.m.mat_aim1, region=+inner_hex & -outer_hex)   # AIM1 wrapper
        gap_cell  = openmc.Cell(fill=self.m.mat_pb,   region=+outer_hex & -bound_hex)   # inter-assembly lead gap

        root = openmc.Universe(cells=[lat_cell, wrap_cell, gap_cell])
        return root

if __name__ == "__main__":
    import materials
    root = Assembly(materials).build()
    geom = openmc.Geometry(root)
    geom.export_to_xml()

    src = openmc.IndependentSource(
        space=openmc.stats.Box((-7.5, -7.5, -1), (7.5, 7.5, 1)),
        energy=openmc.stats.Watt())
    s = openmc.Settings()
    s.source = [src]
    s.batches   = 550
    s.inactive  = 350        # was 40 — let the source converge
    s.particles = 50000      # was 10000 — drives the stat error down toward the pin's ±30 pcm

    ent = openmc.RegularMesh()
    ent.lower_left  = (-8, -8, -1)
    ent.upper_right = ( 8,  8,  1)
    ent.dimension   = (10, 10, 1)
    s.entropy_mesh  = ent     # OpenMC prints entropy per batch; it should plateau before batch 100
    s.export_to_xml()

    openmc.run()