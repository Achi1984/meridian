from fetch60 import *
for c,m in [('MOVR','2024-01'),('WLD','2023-07'),('STX','2023-02'),('APT','2022-10')]:
    a=list(rows(download(month(c+'-USDT-SWAP',m,'fundingrates'))))
    print(a[:3],a[-2:])
