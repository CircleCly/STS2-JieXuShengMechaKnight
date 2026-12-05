"""Author the pose curves and store each clip as a Blender action."""

from dataclasses import dataclass, replace
from math import cos, radians, sin

import bpy
from mathutils import Euler, Quaternion, Vector

from study_clips import CLIPS
from study_rig import direction_rotation, pose_location, pose_rotation


# The character faces -Y. The sword swings along this diagonal across the body.
SWING_REAR = Vector((.22, .975, 0)).normalized()
SWING_SIDE = Vector((SWING_REAR.y, -SWING_REAR.x, 0))
UP = Vector((0, 0, 1))


@dataclass(frozen=True)
class Pose:
    pelvis: tuple = (0, .025, .914)
    pelvis_rotation: tuple = (0, 0, 0)
    spine: tuple = (0, 0, 0)
    chest: tuple = (0, 0, 0)
    head: tuple = (0, 0, 0)
    sword: tuple = (-.373, -.182, 1.094, -136, -.06, .07)
    cup: tuple = (.37, .01, 1.128, 0, 0)
    primary_grip: float = 1
    follow: tuple = (0, 0, 0)
    show_cup: float = 0
    hand_l: tuple = (.378, -.017, 1.036)
    hand_r: tuple = (-.454, -.095, 1.042)
    hand_l_rotation: tuple = (0, 0, 0)
    hand_r_rotation: tuple = (0, 0, 0)
    elbow_l: tuple = (.615, .129, 1.15)
    elbow_r: tuple = (-.76, .126, 1.19)
    feet_l: tuple = (.270, .093, .158, 0, 0, 0)
    feet_r: tuple = (-.283, -.121, .158, 0, 0, 0)
    knee_l: tuple | None = None
    knee_r: tuple | None = None
    cloth: tuple = (0, 0, 0, 0, .12, .12)
    settle_cloth: float = 0
    rage: float = 0
    rage_sway: float = 0


GUARD = Pose()
WOUNDED = replace(
    GUARD, pelvis=(-.028, -.038, .816), pelvis_rotation=(11, -8, -10),
    spine=(8, -4, -4), chest=(6, -2, -3), head=(4, 6, -7),
    sword=(-.454, -.341, .833, -117, -.07, .05), hand_l=(.303, -.203, 1.015),
    elbow_l=(.72, -.24, 1.06), elbow_r=(-.91, -.45, 1.09),
    feet_l=(.295, .116, .158, 0, 0, -4), feet_r=(-.371, -.242, .158, 0, 0, -3),
    cloth=(.10, .04, .14, .03, .17, .31), settle_cloth=.13,
)
CHARGED = replace(
    WOUNDED, pelvis=(.015, -.008, .754), pelvis_rotation=(12, -7, -11),
    spine=(7, -3, -3), chest=(4, -2, 6), head=(-12, 2, -8),
    sword=(-.059, -.341, 1.136, -43, -.14, .11), follow=(1, 0, 0),
    elbow_l=(.75, -.21, 1.21), elbow_r=(-.76, -.32, 1.19),
    cloth=(.32, .37, .48, .33, .44, .51), settle_cloth=0, rage=.76,
)


def idle_poses():
    return {
        1: GUARD,
        19: replace(GUARD, pelvis=(0, .025, .920), chest=(.6, -.4, .7), head=(.8, .4, -1.4),
                    cloth=(.12, .19, .20, .17, .12, .12)),
        37: replace(GUARD, chest=(.12, .2, .3), head=(.2, .6, .8), cloth=(-.02, .04, .03, .08, .12, .13)),
        55: replace(GUARD, pelvis=(0, .025, .911), chest=(-.5, .4, -.65), head=(-.7, -.8, 1.4),
                    cloth=(-.16, -.13, -.19, -.15, .12, .12)),
        72: GUARD,
    }


def drink_poses():
    reach = replace(GUARD, chest=(1.2, -1.7, -5), head=(3, -1, -3),
                    elbow_l=(.65, -.10, .87), cloth=(.13, .12, .20, -.06, .47, .14),
                    follow=(0, 1, 0), show_cup=1)
    sip = replace(reach, pelvis=(-.011, .014, .919), chest=(-3.5, -2, -1), head=(-21, 1, -2),
                  elbow_l=(.61, -.18, .83), cup=(.15, -.175, 1.79, -64, -12),
                  follow=(0, 1, 1), cloth=(.18, .12, .35, .34, .68, .13))
    return {
        1: GUARD,
        9: replace(GUARD, chest=(1.3, -1.4, -2), head=(2, 0, 1), hand_l=(.34, .11, 1.067),
                   elbow_l=(.68, .05, 1.22), cup=(.35, .21, 1.20, 6, -6)),
        13: replace(GUARD, chest=(1.4, -2.2, -6), head=(4, -1, 2), hand_l=(.45, -.08, 1.07),
                    elbow_l=(.63, -.10, 1.06), cup=(.416, -.038, 1.27, -4, -8),
                    follow=(0, 1, 0), show_cup=1, cloth=(.07, .08, .06, .05, .24, .15)),
        22: replace(reach, cup=(.333, -.290, 1.567, -6, 3), elbow_l=(.65, -.062, .82)),
        30: replace(reach, cup=(.312, -.359, 1.665, -9, 4)),
        38: replace(reach, cup=(.227, -.337, 1.743, -21, -2), head=(-4.5, .1, -4),
                    elbow_l=(.66, -.15, .84), cloth=(.15, .15, .22, .08, .51, .13)),
        46: replace(reach, cup=(.116, -.236, 1.781, -41, -8), head=(-12, 2, -4),
                    elbow_l=(.65, -.17, .84), cloth=(.16, .15, .24, .20, .58, .13)),
        53: sip,
        57: replace(sip, head=(-23.5, 1, -3), cup=(.15, -.18, 1.79, -72, -12)),
        61: replace(sip, head=(-17, 2, -1), cup=(.15, -.17, 1.79, -60, -10)),
        68: replace(reach, cup=(.258, -.333, 1.614, -13, -4), head=(0, 1, -3)),
        76: replace(reach, cup=(.352, -.206, 1.429, -6, -1), head=(1, 1, -2),
                    cloth=(.07, .06, .11, .10, .35, .12)),
        84: replace(GUARD, cup=(.325, .153, 1.218, 0, -3), hand_l=(.392, -.05, 1.047),
                    elbow_l=(.70, .03, 1.16), follow=(0, 1, 0), show_cup=1,
                    cloth=(-.08, -.01, -.04, -.05, .24, .12)),
        87: replace(CHARGED, pelvis=(.011, .012, .835), pelvis_rotation=(6, -3, -9),
                    sword=(-.211, -.281, 1.091, -87, -.12, .12), hand_l=(.30, -.15, 1.061),
                    follow=(.30, 0, 0), cloth=(.17, .25, .26, .19, .29, .35), rage=.22, rage_sway=-.3),
        92: CHARGED,
    }


def cleave_poses():
    def raised(pose, height):
        positions = ("pelvis", "sword", "elbow_l", "elbow_r", "feet_l", "feet_r", "hand_l", "hand_r")
        values = {}
        for name in positions:
            x, y, z, *other = getattr(pose, name)
            values[name] = (x, y, z + height, *other)
        return replace(pose, **values)

    charge = replace(GUARD, pelvis=(.014, .024, .86), pelvis_rotation=(6, -3, 4),
                     spine=(5, -2, 3), chest=(1, 1, -2), head=(-10, 2, -3),
                     elbow_l=(.76, -.20, 1.30), elbow_r=(-.80, -.38, 1.30),
                     follow=(1, 0, 0), cloth=(.28, .28, .37, .21, .53, .71))
    air = replace(charge, pelvis=(.059, -.113, 1.168), pelvis_rotation=(-5, -7, 1),
                  spine=(-4, -1, -4), chest=(-6, 1, -3), head=(0, 1, -6),
                  elbow_l=(.76, -.38, 1.98), elbow_r=(-.72, -.52, 1.90),
                  feet_l=(.29, .14, .445, -22, 0, -12), feet_r=(-.34, -.34, .633, -18, 0, 6),
                  cloth=(.69, .92, .90, .86, .43, .52))
    land = replace(charge, pelvis=(.006, -.144, .664), pelvis_rotation=(24, 4, -10),
                   spine=(12, 4, 0), chest=(8, 0, 6), head=(-16, -4, 2),
                   sword=(-.073, -.624, .808, -128, -.08, .12),
                   elbow_l=(.78, -.48, 1.13), elbow_r=(-.69, -.46, 1.06),
                   feet_l=GUARD.feet_l, feet_r=(-.346, -.446, .158, 0, 0, 0),
                   cloth=(.88, .91, .82, .72, .47, .56), rage=1, rage_sway=.85)
    return {
        1: CHARGED,
        8: replace(CHARGED, pelvis=(.025, .034, .725), spine=(9, -4, -4), chest=(5, -1, 4),
                   head=(-10, 2, -6), sword=(-.063, -.353, 1.064, -68, -.14, .13),
                   cloth=(.44, .43, .59, .41, .50, .56), rage=.98, rage_sway=.67),
        11: replace(charge, pelvis=(.018, .047, .789), sword=(-.054, -.350, 1.195, -49, -.12, .17),
                    hand_l=(.214, -.272, 1.116), feet_r=(-.335, -.211, .158, 0, 0, -2),
                    cloth=(.43, .45, .58, .37, .43, .52), rage=.91, rage_sway=.38),
        15: replace(charge, pelvis=(.017, .051, .822), sword=(-.041, -.337, 1.334, -11, -.14, .18),
                    hand_l=(.158, -.341, 1.18), rage=.85, rage_sway=-.12),
        22: raised(replace(charge, pelvis=(.023, -.016, .967), spine=(-4, 2, -6), head=(-3, 2, -7),
                           sword=(.068, -.231, 1.898, 61, .14, .23),
                           elbow_l=(.74, -.30, 1.78), elbow_r=(-.70, -.36, 1.74),
                           feet_l=(.27, .106, .202, -13, 0, -5), feet_r=(-.30, -.27, .27, -10, 2, 3),
                           cloth=(.53, .73, .61, .48, .55, .68), rage=.81, rage_sway=-.42), .085),
        27: raised(replace(air, pelvis=(.055, -.087, 1.118), sword=(.093, -.152, 2.095, 88, .09, .28),
                           rage=.83, rage_sway=.35), .295),
        30: raised(replace(air, sword=(.092, -.164, 2.132, 94, .13, .29),
                           rage=.86, rage_sway=.56), .394),
        34: raised(replace(air, pelvis=(.055, -.133, 1.168), chest=(-2, 0, -6),
                           sword=(.074, -.279, 2.075, 92, .16, .34),
                           rage=.91, rage_sway=-.16), .306),
        37: replace(air, pelvis=(.038, -.168, 1.283), chest=(6, -1, -2), head=(-3, 0, -7),
                    elbow_l=(.73, -.36, 1.90), elbow_r=(-.72, -.43, 1.76),
                    sword=(.020, -.435, 1.837, 37, .16, .41),
                    feet_l=(.286, .151, .588, -19, 0, -5), feet_r=(-.334, -.397, .571, -18, 0, 7),
                    cloth=(.81, .93, .87, .74, .58, .68), rage=.95, rage_sway=-.54),
        39: replace(air, pelvis=(.021, -.188, 1.089), chest=(10, -1, 0), head=(-4, 1, -6),
                    elbow_l=(.73, -.36, 1.74), elbow_r=(-.73, -.45, 1.61),
                    sword=(.002, -.484, 1.550, -36, .12, .30),
                    feet_l=(.280, .129, .359, -17, 0, -4), feet_r=(-.340, -.430, .329, -15, 0, 4),
                    cloth=(.83, .92, .91, .74, .62, .74), rage=.97, rage_sway=.39),
        41: replace(land, pelvis=(.009, -.162, .847), pelvis_rotation=(19, 3, -9),
                    sword=(-.069, -.620, 1.036, -99, -.015, .19),
                    feet_l=(.275, .112, .218, -9, 0, -2), feet_r=(-.345, -.441, .196, -5, 0, 0),
                    cloth=(.86, .94, .94, .77, .54, .65), rage=.99, rage_sway=.62),
        43: land,
        47: replace(land, pelvis=(.008, -.144, .697), pelvis_rotation=(22, 4, -9),
                    sword=(-.065, -.592, .845, -126, -.09, .12),
                    cloth=(.58, .40, .54, .38, .48, .61), rage=.94, rage_sway=-.52),
        51: replace(land, pelvis=(.010, -.129, .757), pelvis_rotation=(16, 4, -7), spine=(7, 3, 0),
                    chest=(6, 0, 5), head=(-12, -4, 1), sword=(-.052, -.547, .955, -125, -.08, .12),
                    cloth=(.42, .52, .42, .50, .45, .54), rage=.81, rage_sway=.23),
        58: replace(land, pelvis=(.006, -.099, .828), pelvis_rotation=(11, 3, -6), spine=(6, 3, 0),
                    chest=(3, 0, 3), sword=(.042, -.431, 1.112, -123, -.08, .10),
                    cloth=(.24, .41, .51, .48, .34, .53), rage=.38, rage_sway=-.15),
        69: replace(GUARD, pelvis=(.031, -.035, .910), chest=(1, 0, 2), head=(-1, 0, -3),
                    sword=(-.32, -.224, 1.02, -124, -.07, .06), hand_l=(.382, -.149, 1.035),
                    feet_l=(.270, .093, .158, 0, 0, 0), feet_r=(-.336, -.296, .25, -4, 0, 0),
                    cloth=(.17, .28, .27, .31, .19, .31)),
        79: replace(GUARD, pelvis=(.008, .022, .918), chest=(-1, 0, 2),
                    cloth=(-.13, -.08, -.18, -.15, .13, .15)),
        87: GUARD,
    }


def charge_poses():
    recoil = replace(GUARD, pelvis=(.037, .048, .856), pelvis_rotation=(7, -5, -7),
                     spine=(6, -5, -8), chest=(3, -2, 1), head=(-2, 1, -6),
                     sword=(-.327, -.139, .885, -152, -.05, .15),
                     hand_l=(.353, -.237, 1.13), hand_l_rotation=(-21, -6, -8),
                     cloth=(.13, .10, .25, .08, .34, .22))
    sprint = replace(recoil, pelvis=(-.27, -.25, 1.025), pelvis_rotation=(18, -8, -16),
                     spine=(8, -6, -7), chest=(6, -2, 4), head=(-13, 2, -7),
                     sword=(-.558, -.55, 1.183, -105, -.09, .20),
                     hand_l=(.104, -.504, 1.185), hand_l_rotation=(-42, 5, -14),
                     elbow_l=(.50, -.30, 1.48), elbow_r=(-1.06, -.35, 1.24),
                     feet_l=(-.032, .026, .315, -31, -3, 6),
                     feet_r=(-.619, -.457, .56, -10, 3, -10),
                     cloth=(.64, .72, .75, .52, .50, .36))
    land = replace(sprint, pelvis=(-.545, -.335, .773), pelvis_rotation=(17, -5, -14),
                   spine=(7, -5, -9), chest=(7, -1, 5), head=(-13, 5, -9),
                   sword=(-.772, -.679, .903, -112, -.08, .17),
                   hand_l=(-.197, -.481, 1.018), hand_l_rotation=(-31, -7, -16),
                   elbow_l=(.26, -.22, 1.15), elbow_r=(-1.10, -.62, 1.13),
                   feet_l=(-.191, -.093, .172, -12, -1, -6),
                   feet_r=(-.874, -.542, .158, 0, 0, -7),
                   cloth=(.76, .55, .85, .65, .42, .40))
    return {
        1: GUARD,
        6: recoil,
        11: replace(sprint, pelvis=(-.080, -.088, .936), sword=(-.448, -.285, 1.077, -127, -.10, .20),
                    hand_l=(.224, -.361, 1.147), feet_l=(.125, .059, .205, -27, -3, 8),
                    feet_r=(-.470, -.370, .418, -8, 0, -6), cloth=(.41, .43, .56, .34, .45, .29)),
        16: sprint,
        22: land,
        25: replace(land, pelvis=(-.535, -.314, .808), sword=(-.744, -.620, .936, -115, -.10, .14),
                    feet_l=(-.181, -.085, .158, 0, 0, -8), cloth=(.55, .41, .64, .54, .38, .31)),
        30: replace(land, pelvis=(-.35, -.18, .833), pelvis_rotation=(8, 4, -5), spine=(3, -5, -2),
                    head=(-7, 5, -3), sword=(-.625, -.455, .924, -127, -.1, .08),
                    hand_l=(.040, -.241, 1.066), feet_l=(.17, .058, .234, -8, 0, -3),
                    feet_r=(-.732, -.432, .238, 0, 0, -7), cloth=(.40, .28, .41, .35, .25, .26)),
        36: replace(GUARD, pelvis=(-.103, -.057, .868), chest=(4, -3, -3), head=(-4, 1, -3),
                    sword=(-.486, -.198, .970, -133, -.1, .07),
                    feet_r=(-.475, -.261, .222, -8, 0, -4), cloth=(.22, .24, .26, .15, .18, .18)),
        43: GUARD,
    }


def flame_poses():
    load = replace(GUARD, pelvis=(.020, .057, .85), pelvis_rotation=(5, 7, 6), spine=(7, -3, 6),
                   chest=(3, 3, 5), head=(1, 0, -14),
                   sword=(-.329, -.161, .988, -131, -.11, .08),
                   hand_l=(.318, -.227, 1.158), hand_l_rotation=(-12, -8, -5),
                   elbow_l=(.64, -.01, 1.18), elbow_r=(-.77, -.23, 1.12),
                   cloth=(.29, .26, .35, .17, .38, .28))
    strike = replace(load, pelvis=(-.166, -.103, .827), pelvis_rotation=(15, -3, -18),
                     spine=(6, -4, -12), chest=(2, -3, -7), head=(-17, 3, -13),
                     sword=(-.642, -.415, 1.342, -77, .10, .06),
                     hand_l=(.305, .120, 1.18), hand_l_rotation=(-11, -8, 12),
                     elbow_l=(.65, .27, 1.17), elbow_r=(-1.07, -.49, 1.04),
                     feet_l=(.282, .108, .158, 0, 0, -4), feet_r=(-.459, -.239, .158, 0, 0, -10),
                     cloth=(.70, .71, .74, .62, .38, .48))
    return {
        1: GUARD,
        10: replace(load, pelvis=(.026, .042, .885), sword=(-.332, -.139, 1.031, -135, -.11, .07),
                    cloth=(.12, .15, .20, .14, .20, .18)),
        18: load,
        24: replace(strike, pelvis=(-.076, -.062, .854), chest=(1, -3, -1),
                    sword=(-.523, -.321, 1.157, -109, -.04, .16),
                    feet_r=(-.408, -.201, .204, -10, 0, -7),
                    cloth=(.44, .46, .58, .32, .40, .45)),
        30: strike,
        35: replace(strike, pelvis=(-.194, -.116, .827), chest=(4, -4, -2),
                    sword=(-.668, -.442, 1.227, -93, .06, .11),
                    cloth=(.74, .61, .78, .53, .39, .41)),
        45: replace(strike, pelvis=(-.156, -.071, .823), pelvis_rotation=(12, 0, -10),
                    spine=(6, -3, -3), chest=(2, 1, 1), head=(-8, 3, -11),
                    sword=(-.560, -.354, .906, -127, -.04, .09),
                    hand_l=(.386, .016, 1.03), cloth=(.31, .33, .40, .35, .31, .42)),
        57: replace(GUARD, pelvis=(-.068, -.026, .877), spine=(5, -2, -4), head=(2, 1, -6),
                    sword=(-.445, -.188, .980, -133, -.09, .05),
                    feet_l=(.282, .108, .158, 0, 0, -3),
                    feet_r=(-.344, -.188, .218, -7, 0, -4), cloth=(.21, .18, .24, .17, .20, .21)),
        67: replace(GUARD, pelvis=(-.018, .022, .912), chest=(1, 1, 1),
                    cloth=(-.09, -.05, -.09, -.08, .13, .13)),
        75: GUARD,
    }


def hurt_poses():
    recoil = replace(GUARD, pelvis=(.091, .085, .853), pelvis_rotation=(-10, 13, 3),
                     spine=(-12, 7, 6), chest=(-9, 5, 5), head=(-8, 6, 4),
                     sword=(-.228, -.016, 1.174, -106, -.10, .19),
                     hand_l=(.561, .083, 1.294), hand_l_rotation=(-31, -16, 4),
                     elbow_l=(.91, -.02, 1.29), elbow_r=(-.74, -.01, 1.21),
                     feet_l=(.382, .157, .186, -17, 0, -4),
                     cloth=(.28, .40, .40, .36, .42, .30))
    return {
        1: GUARD,
        4: replace(recoil, pelvis=(.052, .049, .887), head=(-11, 1, 1),
                   sword=(-.278, -.010, 1.173, -111, -.10, .19), cloth=(.07, .10, .02, .05, .38, .22)),
        8: recoil,
        13: replace(recoil, pelvis=(.124, .077, .823), pelvis_rotation=(-3, 11, 1),
                    spine=(4, 1, 3), chest=(3, 3, 2), head=(11, 3, -5),
                    sword=(-.199, -.091, 1.042, -126, -.07, .12),
                    hand_l=(.493, -.119, 1.101), feet_l=(.382, .157, .158, 0, 0, -6),
                    cloth=(.44, .25, .57, .51, .32, .29)),
        21: replace(GUARD, pelvis=(.050, .057, .86), pelvis_rotation=(3, 5, 0),
                    spine=(5, 3, 3), head=(7, .6, -2), sword=(-.329, -.100, 1.034, -132, -.09, .08),
                    hand_l=(.48, -.032, 1.081), feet_l=(.345, .120, .221, -9, 1, -6),
                    cloth=(-.16, .14, -.18, .16, .19, .23)),
        28: replace(GUARD, pelvis=(.009, .025, .904), chest=(1.5, .8, 1),
                    cloth=(.09, -.08, .08, -.04, .15, .12)),
        35: GUARD,
    }


def wounded_hit_poses():
    buckle = replace(WOUNDED, pelvis=(-.067, -.138, .665), pelvis_rotation=(28, -7, -14),
                      spine=(13, -5, -9), chest=(9, -4, -5), head=(13, 5, -6),
                      sword=(-.558, -.468, .631, -106, -.12, .10),
                      hand_l=(.048, -.357, 1.078), hand_l_rotation=(-50, 4, -52),
                      elbow_l=(.63, -.28, .94), elbow_r=(-.90, -.65, .88),
                      cloth=(.54, .31, .57, .38, .56, .43))
    return {
        1: GUARD,
        5: replace(GUARD, pelvis=(.065, .082, .854), pelvis_rotation=(-10, 14, 6),
                   spine=(-9, 6, 8), chest=(-8, 4, 3), head=(-11, 8, 6),
                   sword=(-.203, -.032, 1.161, -112, -.08, .18),
                   hand_l=(.492, -.118, 1.213), hand_l_rotation=(-18, -8, -4),
                   feet_l=(.295, .116, .181, -15, 0, -4), cloth=(.30, .31, .42, .29, .44, .42)),
        11: replace(buckle, pelvis=(.003, -.069, .749), pelvis_rotation=(14, 1, -8),
                    spine=(9, -2, -5), chest=(8, -4, -4), head=(12, 3, -5),
                    sword=(-.415, -.319, .814, -111, -.10, .13),
                    feet_r=(-.333, -.214, .204, -9, 0, -3),
                    hand_l=(.148, -.352, 1.155), cloth=(.52, .34, .57, .40, .52, .38)),
        17: buckle,
        24: replace(buckle, pelvis=(-.085, -.107, .715), pelvis_rotation=(20, -8, -13),
                    spine=(11, -3, -5), head=(10, 7, -9),
                    sword=(-.527, -.402, .693, -108, -.11, .08),
                    hand_l=(.126, -.302, 1.119), cloth=(.44, .24, .51, .24, .46, .34)),
        34: replace(WOUNDED, pelvis=(-.041, -.058, .801), chest=(8, -2, -3), head=(8, 6, -7),
                    sword=(-.322, -.296, .921, -100, -.08, .08), follow=(.32, 0, 0),
                    hand_l=(.270, -.161, 1.062), cloth=(.23, .13, .21, .12, .34, .27),
                    rage=.24, rage_sway=-.4),
        41: CHARGED,
    }


def charged_idle_poses():
    return {
        1: CHARGED,
        20: replace(CHARGED, pelvis=(.017, -.018, .735), chest=(5.6, -2.8, 6.5), head=(-10.5, 2.8, -9),
                    sword=(-.066, -.348, 1.114, -46, -.12, .11),
                    cloth=(.46, .45, .59, .45, .47, .55), rage=.83, rage_sway=-.72),
        39: replace(CHARGED, pelvis=(.020, -.022, .717), spine=(9, -4, -3), head=(-9, 3, -9),
                    sword=(-.071, -.354, 1.097, -49, -.11, .095),
                    cloth=(.52, .49, .63, .42, .50, .57), rage=.98, rage_sway=.75),
        57: replace(CHARGED, pelvis=(.016, -.015, .738), head=(-11, 2, -8.5),
                    sword=(-.062, -.347, 1.120, -45, -.13, .10),
                    cloth=(.36, .41, .47, .37, .47, .52), rage=.85, rage_sway=-.33),
        72: CHARGED,
    }


def die_poses():
    kneel = replace(WOUNDED, pelvis=(-.079, -.198, .485), pelvis_rotation=(22, -8, -21),
                    spine=(17, -5, -7), chest=(11, -5, 3), head=(2, 14, -4),
                    sword=(-.673, -.573, .455, -100, -.16, .06),
                    hand_l=(.086, -.417, .676), hand_l_rotation=(-47, 0, -30),
                    elbow_l=(.54, -.36, .77), elbow_r=(-.85, -.68, .76),
                    feet_l=(.385, .23, .182, -22, -5, -12), feet_r=(-.456, -.383, .181, 4, -5, -11),
                    knee_l=(.58, -.58, .12), knee_r=(-.57, -.63, .12),
                    cloth=(.49, .22, .45, .18, .47, .39), settle_cloth=.29)
    sword_floor = (-.476, -.610, .080, -91, -1.13, .0)
    fallen = replace(kneel, pelvis=(-.025, -.112, .235), pelvis_rotation=(75, -14, -33),
                     spine=(10, -4, -3), chest=(1, -5, 5), head=(-14, 17, 15),
                     sword=sword_floor, primary_grip=0,
                     hand_l=(-.433, -.689, .149), hand_r=(-.740, -.653, .134),
                     hand_l_rotation=(-84, -14, -26), hand_r_rotation=(-83, -9, -32),
                     elbow_l=(.15, -.82, .24), elbow_r=(-.85, -.45, .275),
                     feet_l=(.458, .482, .205, 20, -16, -25), feet_r=(.28, .566, .228, 14, -14, -28),
                     knee_l=(.68, -.12, .12), knee_r=(-.19, .38, .126),
                     cloth=(0, 0, 0, 0, .36, .26), settle_cloth=1)
    return {
        1: CHARGED,
        7: replace(WOUNDED, pelvis=(-.057, -.057, .783), pelvis_rotation=(8, -11, -11),
                   spine=(12, -7, -4), head=(9, 10, -8), sword=(-.525, -.265, .851, -117, -.10, .08),
                   hand_l=(.271, -.229, .804), cloth=(.24, .12, .32, .23, .25, .36),
                   rage=.33, rage_sway=-.44),
        17: kneel,
        25: replace(kneel, pelvis=(-.111, -.214, .349), pelvis_rotation=(42, -12, -25),
                    spine=(17, -4, -4), head=(-12, 10, 0),
                    sword=(-.629, -.638, .223, -97, -.57, .05), primary_grip=.68,
                    hand_l=(.006, -.526, .384), hand_r=(-.679, -.66, .235),
                    hand_l_rotation=(-64, -8, -22), hand_r_rotation=(-68, -11, -24),
                    feet_l=(.434, .346, .185, 10, -12, -18),
                    feet_r=(-.226, -.22, .188, -20, -10, -20),
                    cloth=(.26, .16, .34, .16, .45, .41), settle_cloth=.56),
        32: replace(fallen, pelvis=(-.075, -.177, .265), pelvis_rotation=(53, -17, -27),
                    spine=(15, -5, -4), chest=(8, -6, 5), head=(-9, 11, 4),
                    sword=(-.509, -.616, .104, -94, -1.23, .02),
                    hand_l=(-.172, -.639, .182), hand_r=(-.697, -.649, .130),
                    feet_l=(.443, .412, .209, 18, -13, -20), feet_r=(.020, .09, .218, 10, -13, -25),
                    cloth=(.14, .05, .21, .11, .43, .34), settle_cloth=.78),
        43: replace(fallen, pelvis=(-.032, -.125, .227), pelvis_rotation=(69, -14, -31),
                    head=(-17, 15, 13), hand_l=(-.351, -.673, .121),
                    feet_r=(.146, .411, .234, 14, -15, -27),
                    cloth=(.08, .04, .16, .10, .37, .28), settle_cloth=.94),
        54: replace(fallen, pelvis=(-.023, -.112, .239), head=(-15, 17, 15),
                    cloth=(.02, .01, .07, .03, .36, .26)),
        65: fallen,
        81: fallen,
    }


POSES = {
    "idle_loop": idle_poses,
    "wind_up": drink_poses,
    "attack_cleave": cleave_poses,
    "charge": charge_poses,
    "attack_flame": flame_poses,
    "hurt": hurt_poses,
    "hurt_wound": wounded_hit_poses,
    "die": die_poses,
    "idle_loop_wound": charged_idle_poses,
}


def euler(angles):
    return Euler(tuple(radians(a) for a in angles), "XYZ").to_quaternion()


def sword_rotation(angle, roll, depth, grip):
    theta = radians(angle)
    z = (SWING_REAR * sin(theta) + UP * cos(theta) + SWING_SIDE * depth).normalized()
    x = SWING_REAR * cos(theta) - UP * sin(theta)
    y = z.cross(x)
    return direction_rotation(x, y, z) @ Quaternion((0, 0, 1), roll - .51 * grip)


def relaxed_wrist_rotation(bone, side):
    fingers = (bone.tail_local - bone.head_local).normalized()
    across = Vector((0, 1 if side == "L" else -1, 0))
    across = (across - fingers * across.dot(fingers)).normalized()
    return direction_rotation(across, fingers, across.cross(fingers))


def key_pose(rig, frame, pose, hand_rest, rotations):
    bones = rig.pose.bones

    def key_position(name, point):
        pose_location(bones[name], point)
        bones[name].keyframe_insert("location", frame=frame, group=name)

    def key_rotation(name, quaternion, relative=False):
        bone = bones[name]
        pose_rotation(bone, quaternion, relative)
        if name in rotations:
            bone.rotation_quaternion.make_compatible(rotations[name])
        rotations[name] = bone.rotation_quaternion.copy()
        bone.keyframe_insert("rotation_quaternion", frame=frame, group=name)

    def key_constraint(name, constraint, influence):
        target = bones[name].constraints[constraint]
        target.influence = influence
        target.keyframe_insert("influence", frame=frame, group=name)

    key_position("Pelvis", pose.pelvis)
    for name, angles in (("Pelvis", pose.pelvis_rotation), ("Spine", pose.spine),
                         ("Chest", pose.chest), ("Head", pose.head)):
        key_rotation(name, euler(angles), relative=True)
    key_position("Sword", pose.sword[:3])
    key_rotation("Sword", sword_rotation(*pose.sword[3:], pose.primary_grip))
    key_position("Cup", pose.cup[:3])
    key_rotation("Cup", euler((pose.cup[3], 0, pose.cup[4])))
    for side in ("L", "R"):
        suffix = side.lower()
        hand = getattr(pose, f"hand_{suffix}")
        hand_rotation = getattr(pose, f"hand_{suffix}_rotation")
        key_position(f"Wrist.{side}", hand)
        key_rotation(f"Wrist.{side}", euler(hand_rotation) @ hand_rest[side])
        key_position(f"Elbow pole.{side}", getattr(pose, f"elbow_{suffix}"))
        knee = f"Knee pole.{side}"
        key_position(knee, getattr(pose, f"knee_{suffix}") or bones[knee].bone.head_local)
        foot = getattr(pose, f"feet_{suffix}")
        key_position(f"Ankle.{side}", foot[:3])
        rotation = euler(foot[3:]) @ rig.data.bones[f"Boot.{side}"].matrix_local.to_quaternion()
        key_rotation(f"Ankle.{side}", rotation)
    for name, constraint, influence in (
        ("Wrist.R", "Primary sword grip", pose.primary_grip),
        ("Wrist.L", "Secondary sword grip", pose.follow[0]),
        ("Wrist.L", "Cup grip", pose.follow[1]),
        ("Cup", "Rim to mouth", pose.follow[2]),
    ):
        key_constraint(name, constraint, influence)
    props = ("Cape wind", "Cape lift", "Ribbon wind", "Ribbon lift", "Sleeve L", "Sleeve R", "Show cup",
             "Settle cloth", "Relax hand L", "Relax hand R", "Rage strength", "Rage sway")
    values = (*pose.cloth, pose.show_cup, pose.settle_cloth, 1 - max(pose.follow[:2]), 1 - pose.primary_grip,
              pose.rage, pose.rage_sway)
    for name, value in zip(props, values, strict=True):
        rig[name] = float(value)
        rig.keyframe_insert(f'["{name}"]', frame=frame, group="Cloth and cup")


def animate(rig, scene):
    data = rig.animation_data_create()
    hand_rest = {side: relaxed_wrist_rotation(rig.data.bones[f"Hand.{side}"], side) for side in ("L", "R")}
    actions = []
    for name, clip in CLIPS.items():
        keys = POSES[name]()
        if min(keys) != 1 or max(keys) != clip.count:
            raise ValueError(f"{name} must have keys on frames 1 and {clip.count}")
        rotations = {}
        for frame, pose in keys.items():
            key_pose(rig, frame, pose, hand_rest, rotations)
        action = data.action
        action.name = name
        action.use_fake_user = True
        curves = action.layers[0].strips[0].channelbag(data.action_slot).fcurves
        for curve in curves:
            for point in curve.keyframe_points:
                point.interpolation = "CONSTANT" if curve.data_path == '["Show cup"]' else "BEZIER"
                point.handle_left_type = point.handle_right_type = "AUTO_CLAMPED"
        actions.append((name, action))
        data.action = None

    track = data.nla_tracks.new()
    track.name = "Nine combat actions"
    for name, action in actions:
        clip = CLIPS[name]
        strip = track.strips.new(name, clip.start, action)
        strip.extrapolation = "NOTHING"
        strip.action_frame_end = clip.count
        scene.timeline_markers.new(clip.label, frame=clip.start)
    scene.frame_end = max(clip.start + clip.count - 1 for clip in CLIPS.values())
