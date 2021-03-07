import mjooln as mj
import pandas as pd
fo = mj.Folder('/Users/vemund/dev/data/coin/source/visma')
fi = mj.File.join(fo, 'arbeidstimeliste_2020_all.csv')

df = pd.read_csv(fi, sep=';', decimal=',')

sn = 'Statnett - driftsressurs PMU - Vemund Aarstrand'
kp = 'Kripos - pro-bono arbeid 300t'

mask_sn = df.Prosjekt == sn
mask_kp = df.Prosjekt == kp

inv = df[mask_sn].Timer.sum() * 1330
inv += df[mask_kp].Timer.sum() * 1000
print(inv)

prov = 0.125 * (inv - 1400000)

prov_sn = 0.125 * (df[mask_sn].Timer.sum() * 1330 - 1400000)


