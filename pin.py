import openmc
#openmc.config['cross_sections'] = '/Users/richard/OpenMC/nuclear_data/jeff-3.3-hdf5/cross_sections.xml'
import materials
from states import STATES
import matplotlib.pyplot as plt


# === 0. State
state = 'hot'                      #'hot' or 'cold', sets the reactor temperature state
s = STATES[state]
mats = materials.build_materials(state)

# === 1. Geometry Constants (cm) ===
central_r, fuel_r, gap_r, cladding_r, pitch = (
    s['central_r'],s['fuel_r'], s['gap_r'], s['cladding_r'], s['p_pitch']) 

# === 2. Geometry ===
center_gap_r    = openmc.ZCylinder(r=central_r)   
fuel_outer_r    = openmc.ZCylinder(r=fuel_r)
fuel_gap_r      = openmc.ZCylinder(r=gap_r)
cladding_out_r  = openmc.ZCylinder(r=cladding_r)
bounding_hex = openmc.model.HexagonalPrism(
    edge_length=pitch / 3**0.5,      # flat-to-flat pitch 1.360 → edge length
    orientation='y',                  # or 'x' — match the benchmark's orientation
    boundary_type='reflective'
)

# === 3. Regions ===
center_region   = -center_gap_r
fuel_region     = +center_gap_r & -fuel_outer_r
gap_region      = +fuel_outer_r & -fuel_gap_r
clad_region     = +fuel_gap_r & -cladding_out_r
bound_region    = +cladding_out_r & -bounding_hex

#=== 4. Cells ===
center_cell = openmc.Cell(fill=mats.mat_he, region=center_region)
fuel_cell   = openmc.Cell(fill=mats.mat_mox, region=fuel_region)
gap_cell    = openmc.Cell(fill=mats.mat_he, region=gap_region)
clad_cell   = openmc.Cell(fill=mats.mat_aim1, region=clad_region)
box_cell    = openmc.Cell(fill=mats.mat_pb, region=bound_region)

#=== 5. Universe === 
root_universe = openmc.Universe(cells=(center_cell, fuel_cell, gap_cell, clad_cell, box_cell))
geometry = openmc.Geometry(root_universe)
geometry.export_to_xml()

#=== 5. Distributed Source ===
spatial_dist =openmc.stats.Box(
    lower_left=(-pitch/2, -pitch/2, -pitch),
    upper_right=(pitch/2, pitch/2, pitch),
)

source = openmc.IndependentSource()
source.space = spatial_dist
source.energy = openmc.stats.Watt()
settings = openmc.Settings()
settings.temperature = {'method': 'interpolation'}
settings.source = [source]
settings.batches = 200
settings.inactive = 30
settings.particles = 10000

settings.export_to_xml()

#=== 6. Tallies: n & f ===
fuel_filter = openmc.MaterialFilter(mats.mat_mox)

t_fuel = openmc.Tally(name='fuel_rates')
t_fuel.filters = [fuel_filter]
t_fuel.scores = ['absorption', 'nu-fission']

t_total = openmc.Tally(name='total_abs')
t_total.scores = ['absorption']

openmc.Tallies([t_fuel, t_total]).export_to_xml()

root_universe.plot(width=(pitch, pitch), basis='xy', pixels=(400,400))
plt.savefig('pin_hex.png')

openmc.run()
#print(openmc.config['cross_sections'])

#print(f"Jeff 3.3 Run")




