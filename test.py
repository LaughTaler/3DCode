import numpy as np
import matplotlib.pyplot as plt
d = np.linspace(0, 0.5, 100)
for rate in [5, 20, 50]:
    f = 1.0 * (1 - np.exp(-rate * d))
    plt.plot(d, f, label=f'rate={rate}')
plt.xlabel('Distance d'); plt.ylabel('f(d)'); plt.legend(); plt.show()