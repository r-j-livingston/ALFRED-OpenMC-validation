import openmc

sp = openmc.StatePoint('statepoint.200.h5')
abs_fuel = sp.get_tally(name='fuel_rates').get_values(scores=['absorption']).flatten()[0]
nuf_fuel = sp.get_tally(name='fuel_rates').get_values(scores=['nu-fission']).flatten()[0]
abs_tot = sp.get_tally(name='total_abs').get_values(scores=['absorption']).flatten()[0]

f   = abs_fuel / abs_tot    #utilization  -> target 0.9616
eta = nuf_fuel / abs_fuel   #reproduction -> target 1.4155

print(f"Jeff 3.3")
print(f"k   = {sp.keff}")
print(f"f   = {f:.4f} (benchmark 0.9616/0.9619)") 
print(f"eta = {eta:.4f} (benchmark 1.4155/1.4219)") 