"""Shared A09 landmarks, limb volumes and finger rest axes."""
from geometry import *
SIDES=[(-1,'R'),(1,'L')]
BODY={'base':(506,718,2),'mid':(506,555,3),'top':(506,348,5),'neck':(508,264,9),'crown':(508,116,7)}
ARM={
 'R':[(394,377,2),(385,564,22),(350,753,-11)],
 'L':[(619,377,2),(625,564,22),(658,753,-11)]
}
LEG={
 'R':[(437,735,4),(422.3,1014,-11),(416,1336,12),(413,1423,-66),(410,1453,-128)],
 'L':[(572,735,4),(582.2,1014,-11),(581,1336,12),(587,1423,-66),(592,1453,-128)]
}
TAIL=[(506,684,46),(552,707,105),(614,723,141),(671,719,151),
 (708,685,148),(721,641,133),(716,594,116),(714,552,92),(731,523,71),(766,509,49)]
FINGERS=['index','middle','ring','little','thumb']

def torso_bind(v):
    return segment_weights(v.y,[(315,'neck'),(350,'chest'),(494,'chest'),(600,'spine'),(625,'spine'),(697,'pelvis')])

class Hand:
    def __init__(self,s,side):
        self.s=s
        self.side=side
        self.root=V(ARM[side][2])
        self.alpha=m.radians(23)
        self.across=V((-s*m.sin(self.alpha),0,-m.cos(self.alpha)))
        self.palm=V((-s*m.cos(self.alpha),0,m.sin(self.alpha)))
        self.down=V((0,1,0))
        # In the local palm frame, +u is the thumb side and +w is palmar.
        self.fingers={
         'index': [(16.8,54,0),(19.2,79.6,.6),(20.8,98.5,1.3),(21.8,113.3,2.3)],
         'middle':[(4.8,57,0),(5.0,85.4,.6),(5.0,104.5,1.4),(5.2,120,2.6)],
         'ring':  [(-7.3,55.4,.7),(-8.7,81.6,1.3),(-9.9,100,2.3),(-10.6,114.7,3.4)],
         'little':[(-18,51,2.5),(-22.7,71.3,3.5),(-24.8,84,4.8),(-26.5,96.7,6.1)],
         'thumb': [(13.2,19,1.6),(27,38,8.5),(32,54,13.9),(35,70,20)]
        }
    def __call__(self,u,v,w):
        return self.root+self.across*u+self.down*v+self.palm*w
    def local(self,p):
        t=V(p)-self.root
        return V((t.dot(self.across),t.dot(self.down),t.dot(self.palm)))
    def phalanx(self,finger,n):
        return f'{finger}.{n}.{self.side}'
    def world_joints(self,finger):
        return [self(*q) for q in self.fingers[finger]]
