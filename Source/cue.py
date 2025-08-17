'''
File: cue.py
Author: Jesse Cogswell
Date Created: 8/11/2025
Version 1.0.0
Revisions:

Description:
Class definition of a Cue object'''

from enum import Enum

class CueChange(Enum):
    NONE = 0
    ADD = 1
    DELETE = 2
    UPDATE = 3

class Cue:
    def __init__(self, cue_num, args):
        self.num = cue_num
        
        (self.index,
        self.uid,
        self.label,
        self.up_time,
        self.up_delay,
        self.down_time,
        self.down_delay,
        self.focus_time,
        self.focus_delay,
        self.color_time,
        self.color_delay,
        self.beam_time,
        self.beam_delay,
        self.preheat,
        self.curve,
        self.rate,
        self.mark,
        self.block,
        self.asrt,
        self.link,
        self.follow_time,
        self.hang_time,
        self.all_fade,
        self.loop,
        self.solo,
        self.timecode,
        self.part_count,
        self.notes,
        self.scene,
        self.scene_end,
        self.part_index) = (args)

        self.parts = {}

    def add_part(self, index, part):
        self.parts[index] = part
    
    def get_total_dur(self):
        int_up_dur = 0
        int_down_dur = 0
        focus_dur = 0
        color_dur = 0
        beam_dur = 0

        if self.up_time != -1:
            int_up_dur = self.up_time
            if self.up_delay != -1:
                int_up_dur += self.up_delay
        
        if self.down_time != -1:
            int_down_dur = self.down_time
            if self.down_delay != -1:
                int_down_dur += self.down_delay
        
        if self.focus_time != -1:
            focus_dur = self.focus_time
            if self.focus_delay != -1:
                focus_dur += self.focus_delay
        
        if self.color_time != -1:
            color_dur = self.color_time
            if self.color_delay != -1:
                color_dur += self.color_delay
        
        if self.beam_time != -1:
            beam_dur = self.beam_time
            if self.beam_delay != -1:
                beam_dur += self.beam_delay
        
        return max(int_up_dur, int_down_dur, focus_dur, color_dur, beam_dur)

    def __repr__(self):
        if self.part_count == 0:
            return f"Cue: {'%g'%(self.num)}\t\tTime: {'%g'%(float(self.get_total_dur() / 1000))}\t\tLabel: {self.label}"
        return f"Cue: {'%g'%(self.num)}\t\tTime: {'%g'%(float(self.get_total_dur() / 1000))}\t\tLabel: {self.label}\t\tParts: {self.part_count}"