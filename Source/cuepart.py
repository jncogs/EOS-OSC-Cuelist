'''
File: cuepart.py
Author: Jesse Cogswell
Date Created: 8/12/2025
Version 1.0.0
Revisions:

Description:
Class definition for a CuePart object, inheriting from Cue'''

from cue import Cue

class CuePart(Cue):
    def __init__(self, cue_num, part_num, args):
        super().__init__(cue_num, args)
        self.part_num = part_num
    
    def __repr__(self):
        return f"\tPart: {'%g'%(self.part_num)}\tTime: {'%g'%(float(self.get_total_dur() / 1000))}\t\tLabel: {self.label}\t\tCue: {self.num}"