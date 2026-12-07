import openmc
from states import STATES
from types import SimpleNamespace

def build_materials(state):
    s = STATES[state]        

    #--- 1. Coolant
    mat_pb = openmc.Material(name='Lead Coolant')
    mat_pb.add_element("Pb", 1, "wo")
    mat_pb.set_density("g/cm3", s['rho_pb'])
    mat_pb.temperature = s['T_other']

    #--- 2. Fuel
        #--- 2.1 Uranium
    uo2_comp = {'U234': 0.000226, 'U235': 0.068200, 'U238': 33.601608, 'O16': 66.329966}

    mat_uo2 = openmc.Material(name="Uranium")
    for nuc, ao in uo2_comp.items():
        mat_uo2.add_nuclide(nuc, ao, 'ao')
    mat_uo2.set_density("g/cm3", 10.96)
    mat_uo2.temperature = 293

        #--- 2.2 Plutonium
    puo2_comp = {'O16': 66.329966, 'Pu238': 0.780112, 'Pu239': 18.945972, 'Pu240': 8.955765, 'Pu241': 2.016466,
                'Pu242': 2.530875, "Am241": 0.440844}

    mat_puo2 = openmc.Material(name="Plutonium Oxide")
    for nuc, ao in puo2_comp.items():
        mat_puo2.add_nuclide(nuc, ao, 'ao')
    mat_puo2.set_density("g/cm3", 11.46)
    mat_puo2.temperature = 293

        #--- 2.3 Mix
    mat_mox = openmc.Material.mix_materials([mat_uo2, mat_puo2], [0.795, 0.205], 'wo', name='MOX')
    mat_mox.set_density("g/cm3", s['rho_mox'])
    mat_mox.temperature = s['T_fuel']

    #--- 3. Cladding (AIM1)
    mat_aim1 = openmc.Material(name='AIM1 Cladding')
    mat_aim1.add_element("C", 0.1, 'wo')
    mat_aim1.add_element("Cr", 15, 'wo')
    mat_aim1.add_element("Ni", 15, 'wo')
    mat_aim1.add_element("Mo", 1.2, 'wo')
    mat_aim1.add_element("Si", 0.6, 'wo')
    mat_aim1.add_element("Mn", 1.5, 'wo')
    mat_aim1.add_element("Ti", 0.4, 'wo')
    mat_aim1.add_element("P", 0.03, 'wo')
    mat_aim1.add_element("B", 0.0060, 'wo')
    mat_aim1.add_element("Fe", 66.164, 'wo')
    mat_aim1.set_density("g/cm3", s['rho_aim1'])
    mat_aim1.temperature = s['T_other']

    #--- 4. Neutron Absorber
    mat_b4c = openmc.Material(name="Boron Carbide")
    mat_b4c.add_element('B', 4.0, enrichment=42.0, enrichment_target='B10')
    mat_b4c.add_element('C', 1.0)
    mat_b4c.set_density('g/cm3', s['rho_b4c'])
    mat_b4c.temperature = s['T_abs']

    #--- 5. Helium Gap
    mat_he = openmc.Material(name="Helium")
    mat_he.add_element('He', 1, 'wo')
    mat_he.set_density("g/cm3", 0.00016)
    mat_he.temperature = s['T_other']

    mat = openmc.Materials([mat_pb, mat_mox, mat_aim1, mat_he, mat_b4c])
    mat.export_to_xml()
    return SimpleNamespace(mat_pb=mat_pb, mat_mox=mat_mox,
                           mat_aim1=mat_aim1, mat_he=mat_he, mat_b4c=mat_b4c)
    print("materials.xml written successfully.")

    """
    import openmc.data
    nd = mat_mox.get_nuclide_densities()
    masses = {n: t.percent * openmc.data.atomic_mass(n) for n, t in nd.items()}

    pu_am = ['Pu238','Pu239','Pu240','Pu241','Pu242','Am241']
    u     = ['U234','U235','U238']

    m_pu = sum(masses[n] for n in pu_am)
    m_u  = sum(masses[n] for n in u)
    m_o  = masses['O16']
    total = m_pu + m_u + m_o

    print(f"Pu+Am / total oxide   : {m_pu/total:.4f}")
    print(f"Pu+Am / heavy metal   : {m_pu/(m_pu+m_u):.4f}")
    print(f"PuO2-equiv / total    : {(m_pu + m_o*m_pu/(m_pu+m_u))/total:.4f}")
    """