"""Metric coordinates: X across the hump, Y along its crown, Z up."""
import numpy as np
from math import pi
p=[858.72,1.1152933,.13912457,-.00151146,.74384548,.06571195,-.0213603,.074127,.48607]
def lin(x,pts):
 return np.interp(x,*zip(*pts))
def wave(t,scale,seed):
 # smooth low-frequency irregularities of hand screeding
 k=t/scale; i=np.floor(k); k-=i
 def h(a):
  return 2*((np.sin(a*85.673+seed*4.72)*26343.891)%1)-1
 return h(i)*(1-k)+h(i+1)*k
def boundary(v):
 left=lin(v,[(0,.004),(.075,.002),(.134,-.004),(.18,.001),(.232,-.002),(.277,.001),(.385,-.004),(.43,.002),(.83,.005),(1.23,.008),(1.6,.004)])
 right=lin(v,[(0,1.001),(.19,.999),(.273,1.002),(.405,.994),(.81,1.002),(1.23,1.008),(1.62,1.002)])
 return (left+.0014*wave(v,.025,32)+.001*wave(v,.004,34),right+.0014*wave(v,.023,16)+.0008*wave(v,.005,19))
def band(u):
 # two brush passes on the transverse marking
 n=.00065*wave(u,.013,48)+.00068*wave(u,.002,55)
 m=.00085*wave(u,.020,847)+.00068*wave(u,.0036,27)
 a=lin(u,[(-.3,.205),(-.13,.199),(0,.195),(.24,.194),(.48,.191),(.64,.188),(.88,.188),(.909,.19),(.945,.202),(.974,.187),(1,.182),(1.03,.192),(1.13,.197)])
 b=lin(u,[(-.3,.274),(-.04,.278),(0,.277),(.26,.275),(.5,.279),(.6,.277),(.87,.264),(.90,.258),(.92,.25),(.964,.277),(1,.284),(1.046,.277),(1.12,.285)])
 return a+n, b+m
def end(u):
 return .00065*wave(u,.023,71)+.0005*wave(u,.005,25)+lin(u,[(0,-.001),(.22,-.002),(.58,-.001),(.76,.003),(.91,.004),(1,.002)])
def raised(u,v):
 l,r=boundary(v)
 x=(u-l)/(r-l)
 c=p[8]+.003*np.sin(v*7)
 t=np.abs((x-c)/np.where(x>c,1-c,c))
 shoulder=.245+.025*np.sin(v*3)
 curve=np.where(t<shoulder,1-t*t/(2*shoulder),1+shoulder*.5-t)/(1+shoulder*.5)
 bump=np.maximum(0,curve)*(.0737+.001*np.sin(7*v+2))
 noise=.00024*np.cos(19*u+21*v)+.00021*np.sin(30*u-7*v)+.00011*np.sin(74*u+46*v)+.000054*np.sin(106*v-54*u)
 return np.maximum(0,bump+noise)+.00165
def paint_h(u,v):
 a,b=band(u)
 edge=np.minimum(v-a,b-v)
 return np.clip(edge/.0014+.5,0,1)*(.0012+.00042*np.exp(-((edge-.0015)/.0017)**2))
