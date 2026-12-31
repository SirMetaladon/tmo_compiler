import random
import copy
import time
import turtle  # Initializing Turtle
import math

### Turtle and Screen Setup

ScSz = 380  # Screen Size
screen = turtle.Screen()
screen.colormode(255)
screen.bgcolor("black")
screen.setup(1300, 1000)

Pen = turtle.Turtle()
Pen.speed(0)
Pen.penup()
turtle.tracer(0, 0)
Pen.pencolor("white")
Pen.hideturtle()

### FUNCTIONS ###

# coloratchet function
crt_mov = 1


def crt():

    global crt_mov
    x = crt_mov % 3
    y = math.floor(crt_mov / 3) % 3
    z = math.floor(crt_mov / 9) % 3

    crt_mov = crt_mov + 1

    return [10 + x * 100, 10 + y * 100, 10 + z * 100]


### Fill a Block ###
def fill(x, y, rgb, z):

    Inset = (z / (20 * (Squares / 8))) + 1

    Pen.penup()
    Pen.fillcolor(rgb[0], rgb[1], rgb[2])
    Pen.color(rgb[0], rgb[1], rgb[2])
    Pen.begin_fill()
    Pen.goto(
        -ScSz + ((ScSz * 2) * (x)) / Squares + Inset,
        -ScSz + ((ScSz * 2) * (y)) / Squares + Inset,
    )
    Pen.pendown()
    Pen.goto(
        -ScSz + ((ScSz * 2) * (x)) / Squares + Inset,
        -ScSz + ((ScSz * 2) * (y + 1)) / Squares - Inset,
    )
    Pen.goto(
        -ScSz + ((ScSz * 2) * (x + 1)) / Squares - Inset,
        -ScSz + ((ScSz * 2) * (y + 1)) / Squares - Inset,
    )
    Pen.goto(
        -ScSz + ((ScSz * 2) * (x + 1)) / Squares - Inset,
        -ScSz + ((ScSz * 2) * (y)) / Squares + Inset,
    )
    Pen.goto(
        -ScSz + ((ScSz * 2) * (x)) / Squares + Inset,
        -ScSz + ((ScSz * 2) * (y)) / Squares + Inset,
    )
    Pen.end_fill()
    # thing that shows the height in units
    # Pen.color(255-rgb[0],255-rgb[1],255-rgb[2])
    # Pen.write("  "+str(z), font=("Verdana",20,"bold"))
    Pen.penup()


### rotator
def remapper(Dirr, move):

    if Dirr == 0:
        t = [move[0], move[1] + 1]
    elif Dirr == 1:
        t = [move[1] + 1, -move[0]]
    elif Dirr == 2:
        t = [-move[0], -move[1] - 1]
    else:
        t = [-move[1] - 1, move[0]]

    return t


### draw an arrow
def arrow(L, D, C):

    x = L[0]
    y = L[1]

    Pen.color(C[0], C[1], C[2])

    Pen.penup()

    # Pen.fillcolor(C[0],C[1],C[2])
    Pen.fillcolor(0, 0, 0)
    ext = remapper(D, [0, -0.5])
    BaseX = -ScSz + ((ScSz * 2) * (x + 0.5 + ext[0])) / Squares
    BaseY = -ScSz + ((ScSz * 2) * (y + 0.5 + ext[1])) / Squares
    ext = remapper(D, [0.1 * Scale, (-Fore) * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])

    Pen.pendown()
    Pen.begin_fill()

    ext = remapper(D, [0.1 * Scale, (0.2 - Fore) * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])
    ext = remapper(D, [0.3 * Scale, (0.2 - Fore) * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])
    ext = remapper(D, [0, (0.4 - Fore) * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])
    ext = remapper(D, [-0.3 * Scale, (0.2 - Fore) * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])
    ext = remapper(D, [-0.1 * Scale, (0.2 - Fore) * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])
    ext = remapper(D, [-0.1 * Scale, -Fore * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])
    ext = remapper(D, [0.1 * Scale, -Fore * Scale])
    Pen.goto(BaseX + ext[0], BaseY + ext[1])
    Pen.end_fill()

    Pen.penup()


### revert 1 action


def back(L, D, PID, dat):

    global Loc
    global Dir
    global Draw
    global XP, XN, YP, YN

    Part = Parts[PID]

    Dir = (D - Part[1]) % 4  # revert direction

    final = remapper(Dir, Part[0])
    Loc = [
        L[0] - final[0],
        L[1] - final[1],
        Loc[2] - Part[0][2],
    ]  # Revert the current head location to the beginning of this part

    Box = dat[0]
    dat.pop(0)

    XP = Box[0]
    XN = Box[1]
    YP = Box[2]
    YN = Box[3]

    for en in dat:  # remove the module's footprnt from the grid

        grid[en[0]][en[1]].pop(-1)


Length = 8
Squares = Length * 1  # size of the grid
Height = 121  # 124 #118 #height of the modules in 16-unit blocks (112 * 16 = source unit height inside)

grid = []  # initialize grid entity

Pen.penup()
for x in range(Squares * 2 - 1):

    grid = grid + [[]]

    for y in range(Squares * 2 - 1):
        grid[x].append([-Height])


def combiner(Y):

    LL = [0, -1, 0]
    LD = 0
    Len = 0
    Final = []
    LH = 0

    for T in Y:

        for Block in T[2]:

            B1 = remapper(LD, Block)
            B1.append(Block[2] + LH)
            Fin = []

            for X in range(3):
                Fin.append(B1[X] + LL[X])

            Final.append(Fin)

        DirDat = remapper(LD, T[0])
        DirDat.append(T[0][2])

        # print(T[0],DirDat)

        for X in range(3):
            LL[X] = LL[X] + DirDat[X]

        LD = (LD + T[1]) % 4

        Len = Len + T[0][3]
        LH = LH + T[0][2]

    LL.append(Len)

    End = [LL, LD, Final, Y[0][3]]
    return End


# gridcopy = copy.deepcopy(grid) #make a static blank grid to reset to if needed


def checkSpot(TX, TY, HV):

    global MaxX, MaxY, MinX, MinY

    if TX > MaxX:
        if (TX > Squares * 2 - 1) | (abs(TX - MinX) > Squares - 1):
            return 0
        else:
            MaxX = TX

    elif TX < MinX:
        if (TX < 0) | (abs(MaxX - TX) > Squares - 1):
            return 0
        else:
            MinX = TX

    if TY > MaxY:
        if (TY > Squares * 2 - 1) | (abs(TY - MinY) > Squares - 1):
            return 0
        else:
            MaxY = TY

    elif TY < MinY:
        if (TY < 0) | (abs(MaxY - TY) > Squares - 1):
            return 0
        else:
            MinY = TY

    if (grid[TX][TY][-1] + Height) >= HV:
        return 0

    return 1


def placepart(L, D, PID):

    # L = current location
    # D = current direction
    # PID = part you're trying to place there

    global Loc
    global Dir
    global Draw
    global XP, XN, YP, YN
    global MaxX, MaxY, MinX, MinY

    record = []

    Part = Parts[PID]

    tofill = []

    MaxX = XP
    MaxY = YP
    MinX = XN
    MinY = YN

    if not Draw:

        Add = remapper(D, Part[0])
        Add2 = remapper((D + Part[1]) % 4, [0, 0])

        TestLocX = L[0] + Add[0] + Add2[0]
        TestLocY = L[1] + Add[1] + Add2[1]

        if not checkSpot(TestLocX, TestLocY, L[2] + Part[0][2]):
            return []

    for block in Part[2]:

        rot = remapper(D, block)
        potx = L[0] + rot[0]
        poty = L[1] + rot[1]

        if not Draw:

            if not checkSpot(potx, poty, L[2] + block[2]):
                return []

        tofill.append([potx, poty, L[2] + block[2]])

    # now that we verified all the blocks are valid, place them down

    record = [[XP, XN, YP, YN]]
    XP = MaxX
    XN = MinX
    YP = MaxY
    YN = MinY

    for en in tofill:

        if Draw:
            fill(en[0], en[1], Part[3], en[2])
        else:
            record.append([en[0], en[1]])
            grid[en[0]][en[1]].append(en[2])

    # update the global values to reflect the new position
    final = remapper(D, Part[0])
    Loc = [L[0] + final[0], L[1] + final[1], Loc[2] + Part[0][2]]
    Dir = (D + Part[1]) % 4

    if Draw:  # if draw, make an arrow
        arrow([Loc[0], Loc[1]], Dir, Part[3])

    return record


Parts = []

Draw = 0  # while the pathing is running, don't draw the modules

Blocks = 1  # number of blocks to attempt to place during the generating process (total number of blocsk will be this + 1)
NonMain = (
    0  # number of "extra" blocks that don't have to be on the mainline of the module
)

Used = dict()
Used[(0, 0)] = 1

good = []


Combos = []


def fold(N):

    if N >= 0:
        return N * 2 + 1
    else:
        return -N * 2


def id(x, y):

    return int(math.pow(2, fold(x) - 1) * ((fold(y) * 2) - 1))


def convert(Ar):

    P = []

    for ent in Ar:

        P.append([ent[0], ent[1], 1])

    return P


b4 = dict()


def generator(U, B):

    if B > 0:

        for square in U:

            T = U.copy()

            X = square[0]
            Y = square[1]

            opt = [(1, 0), (-1, 0), (0, 1), (0, -1)]

            for ent in opt:

                if not T.get((X + ent[0], Y + ent[1])):

                    T[(X + ent[0], Y + ent[1])] = 1
                    generator(T, B - 1)
                    T.pop((X + ent[0], Y + ent[1]))

    else:

        for square in U:

            L = []
            S = ""

            for ent in U:

                L.append(str(id(ent[0], ent[1])))

            L.append("t" + str(id(square[0], square[1])))

            L.sort()

            for x in L:

                S = S + x

            if (abs(square[0]) + abs(square[1])) >= Blocks:

                if not b4.get(S):

                    b4[S] = 1

                    for x in range(4):

                        endone = remapper(x, [square[0], square[1]])

                        if not U.get((endone[0], endone[1])):

                            Combos.append(
                                [
                                    [
                                        square[0],
                                        square[1],
                                        (abs(square[0]) + abs(square[1])) * 4 + 2,
                                        (abs(square[0]) + abs(square[1])),
                                    ],
                                    x,
                                    convert(U),
                                    crt(),
                                ]
                            )


# [0,3,4,8,10,11,15,17,0.5], #forest
# [0,1,5,6,10,13,0.1], #tf2
# [5,12,15], #city special score
# [1,16] #mesas

near = [
    # add mountains, forest, laz, metaladon
    [8, 9, 11, 13, 15, 5],  # city
    [6, 12, 10],  # snow
]

Looker = []

for A in range(len(near)):

    Looker = Looker + [dict()]

    for B in near[A]:

        if B != near[A][-1]:

            Looker[-1][B] = near[A][-1]


def scorer(input):

    return 1  # disable this section
    Scr = 0
    Handed = [0, 3, 5, 8, 11, 12, 14, 15, 16, 17]
    Yd = [5]

    for A in range(len(input)):

        for C in Looker:

            B = input[A]

            if A == len(input) - 1:
                break

            D = input[A + 1]

            if C.get(B) != None:
                if C.get(D) != None:
                    if C[B] == C[D]:

                        # print(B,input[A+1])
                        Scr = Scr + C[B]

    """for b in Handed:

        for Y1 in Yd:

            if input.index(Y1) > input.index(b):
                Tt = Tt + 1
            else:
                Tt = Tt - 1

        d1 = input.index(b) + 1
        d2 = input.index(b) - 1
        d3 = input.index(b) + 2
        d4 = input.index(b) - 2

        if d1 < len(input):
            if(input[d1] in Handed):
                Scr = Scr + 0.5
        if d3 < len(input):
            if(input[d3] in Handed):
                Scr = Scr + 0.1

        if(d2 > 0 & input[d2] in Handed):
            Scr = Scr + 0.5
        if(d4 > 0 & input[d4] in Handed):
            Scr = Scr + 0.1
    """

    # Scr = Scr - abs(Tt)*3

    for Y1 in Yd:
        if Y1 in input:
            Scr = Scr - math.floor(abs(input.index(Y1) - len(input) / 2) * 3) * 0.1
        else:
            Scr = Scr - 100

    # prnt(input,round(Scr,2))

    return Scr


###################################

See = 1

###################################

if not See:
    generator(Used, Blocks + NonMain)
    for x in Combos:
        print(x)

else:

    Combos = [1]


for Testpart in Combos:

    if not See:
        Parts = []
        Parts.append(Testpart)

    ""
    ### DONE - DO NOT REISSUE
    # Albert Industrial #0
    # Parts.append([[1,3,9,5],0,[[0,0,1],[1,0,1],[1,1,2],[0,1,3],[0,2,6],[0,3,6],[1,2,7],[1,3,8]],[0,191,255]])
    # Mesa Siding #1
    Parts.append(
        [
            [-2, 0, 30, 7],
            2,
            [
                [0, 0, 1],
                [0, 1, 7],
                [-1, 1, 11],
                [-2, 1, 11],
                [-3, 1, 17],
                [-2, 0, 29],
                [-3, 0, 23],
            ],
            [100, 20, 20],
        ]
    )
    # Laz New Jersey #2
    Parts.append(
        [
            [0, 2, 8, 3],
            0,
            [[0, 0, 1], [0, 1, 4], [1, 1, 4], [0, 2, 7], [1, 2, 4]],
            [255, 93, 0],
        ]
    )
    # Seabo Tropicana #4
    Parts.append(
        [[0, 2, 7, 3], 0, [[0, 0, 1], [0, 1, 4], [0, 2, 6], [1, 2, 6]], [255, 191, 0]]
    )
    # Laz Gorge #6
    Parts.append(
        [
            [-2, 2, 14, 5],
            2,
            [[0, 0, 1], [0, 1, 4], [0, 2, 7], [-1, 2, 10], [-2, 2, 13]],
            [30, 100, 100],
        ]
    )
    # Blue Mill Zone #7
    # Parts.append([[1,1,10,3],2,[[0,0,1],[0,1,5],[1,1,9],[-1,0,1],[-1,1,1]],[100,80,40]]) #4.7k
    # Scythe Yard #8
    Parts.append(
        [
            [-3, 1, 10, 5],
            3,
            [[0, 0, 1], [0, 1, 4], [-1, 1, 7], [-2, 1, 9], [-3, 1, 9]],
            [170, 170, 100],
        ]
    )
    # Laz Snow #9
    Parts.append(
        [
            [3, 0, 11, 4],
            0,
            [[0, 0, 1], [1, 0, 4], [2, 0, 7], [3, 0, 10]],
            [151, 242, 51],
        ]
    )
    # Qwerty Iron Pretzel Mountain
    # Parts.append([[2,0,9,3],1,[[0,0,1],[1,0,4],[2,0,8]],[255-140,255-73,255-72]]) #5.5k
    # "Industrial City Zone"
    # Parts.append(combiner([[[-2,0,9,3],3,[[0,0,1],[-1,0,4],[-2,0,8]],[140,73,72]],[[1,1,10,3],2,[[0,0,1],[0,1,5],[1,1,9],[-1,0,1],[-1,1,1]],[100,80,40]]])) #4.7k
    """

    ### UNFINISHED - DO NOT REISSUE
    #Anyone Stanley 1x1
    #Parts.append([[0,0,4,1],0,[[0,0,2]],[110,110,110]]) #32.1k
    #Mag Anubis Junction
    #Parts.append([[-1,-3,14,5],3,[[0,0,1],[-1,0,4],[-1,-1,7],[-1,-2,10],[-1,-3,13]],[45,150,150]]) #2.2k
    #"""

    ""
    ### DONE
    # Mag City17 #3
    Parts.append([[2, 0, 9, 2], 2, [[0, 0, 1], [1, 0, 22], [2, 0, 8]], [30, 30, 100]])
    # Alpine Climb #5
    Parts.append([[0, 1, 6, 2], 3, [[0, 0, 1], [0, 1, 5]], [30, 100, 30]])
    # Anyone 991 Infra #10
    # Parts.append([[-1,1,10,3],3,[[0,0,1],[-1,0,10],[0,1,5],[-1,1,9]],[120,180,22]])
    # Joeconqueror Downtown #11
    Parts.append([[-2, 0, 9, 3], 3, [[0, 0, 1], [-1, 0, 4], [-2, 0, 8]], [140, 73, 72]])
    # Metal EOTL #12
    Parts.append(
        [
            [-1, 2, 17, 4],
            3,
            [[0, 0, 21], [0, 1, 26], [0, 2, 31], [-1, 2, 36]],
            [170, 123, 46],
        ]
    )  # 4.3k
    # Anyone Wonk #16
    Parts.append(
        [[1, 2, 14, 4], 0, [[0, 0, 1], [0, 1, 5], [0, 2, 9], [1, 2, 14]], [101, 60, 82]]
    )  # 4.3k
    # Joe Branchwood
    Parts.append(
        [[0, 2, 10, 3], 3, [[0, 0, 1], [0, 1, 5], [0, 2, 9], [0, 3, 9]], [160, 22, 233]]
    )  # 5.7k
    # Joe Hagerstown
    Parts.append(
        [
            [-4, 0, 22, 5],
            3,
            [[0, 0, 1], [-1, 0, 6], [-2, 0, 11], [-3, 0, 16], [-4, 0, 21]],
            [36, 85, 148],
        ]
    )
    # TechChris Lumbermill
    # Parts.append([[-1,1,15,4],0,[[0,0,1],[-1,0,5],[0,1,9],[-1,1,14]],[22, 30, 171]]) #7.8k
    # Badlands Freight
    Parts.append([[0, 1, 6, 2], 1, [[0, 0, 1], [0, 1, 5]], [200 - 30, 100, 200 - 30]])
    # Laz Refinery
    # Parts.append([[-2,1,14,4],2,[[0,0,1],[0,1,4],[-1,0,7],[-1,1,10],[-2,1,13]],[59, 54, 209]]) #2.3k
    # Simple 2x1 Module
    Parts.append([[0, 1, 7, 2], 0, [[0, 0, 1], [0, 1, 6]], [220, 100, 60]])

    ####
    # Potential
    # Yukon Module (3x1 pointing left)
    # Parts.append([[2, 0, 10,3], 1, [[0, 0, 1], [1, 0, 1], [2, 0, 1]], [192, 229, 60]]) #4686
    # Champion Milling (3x1 exit pointing left)
    # Parts.append([[0, 2, 16,3], 3, [[0, 0, 1], [0, 1, 8], [0, 2, 15]], [200,180,170]]) #4686
    # Ravine Interchange (3x1 pointing left)
    Parts.append(
        [[-2, 0, 12, 3], 3, [[0, 0, 1], [-1, 0, 6], [-2, 0, 11]], [40, 150, 70]]
    )  # 4686
    # Newburg Yard (3x1)
    # Parts.append([[0, 2, 16, 2], 0, [[0, 0, 1], [0, 1, 8], [0, 2, 15]], [110, 220, 10]]) #5458
    # Goldstone Yard
    Parts.append(
        [
            [-3, 2, 17, 6],
            3,
            [[0, 0, 1], [0, 1, 4], [0, 2, 7], [-1, 2, 10], [-2, 2, 13], [-3, 2, 16]],
            [163, 56, 75],
        ]
    )  # 17233
    #

    #'''
    """
    ### UNFINISHED
    #badlands but reversed (small 2x1)
    Parts.append([[-1, 0, 6, 1], 3, [[0, 0, 1], [-1, 0, 1]], [210, 210, 10]]) #141901
    #Rusty small L
    Parts.append([[1, 1, 14, 2], 0, [[0, 0, 1], [1, 0, 7], [1, 1, 13]], [210, 110, 10]]) #5558
    #Anyone 3x1 straight
    Parts.append([[0, 2, 12, 2], 0, [[0, 0, 1], [0, 1, 6], [0, 2, 11]], [110, 110, 10]])
    #Doge Module #15 (badlands)
    Parts.append([[0,1,6,2],1,[[0,0,1],[0,1,5]],[155-30,55,155]]) #12.4k
    #Ballistic Michigan #11 3x1 straight
    Parts.append([[0,2,10,3],0,[[0,0,1],[0,1,5],[0,2,9]],[255,50,10]]) #8.1k
    #Pain Unknown  #15 (infra but exit is 1 down)
    Parts.append([[-1,0,8,4],3,[[0,0,1],[-1,0,7],[0,1,3],[-1,1,5]],[220,31,212]]) #7.7k
    #BlackIce Terminal (4x long alpine)
    Parts.append([[0,3,14,4],3,[[0,0,1],[0,1,5],[0,2,9],[0,3,13]],[13, 209, 122]]) #4.2k
    #papyrus module (wonky shape)
    Parts.append([[1, 2, 14,4], 3, [[0, 0, 1], [1, 0, 1], [1, 1, 1], [1, 2, 1]], [123, 43, 64]]) #2383
    #Mausmix Unknown (eotl)
    Parts.append([[-1,2,17,4],3,[[0,0,1],[0,1,6],[0,2,11],[-1,2,16]],[100,200,150]]) #8.1k
    #gm_warehouse module 3x1
    Parts.append([[0,2,15,3],0,[[0,0,1],[0,1,6],[0,2,11]],[49, 50, 53]]) #7.8k
    #Laz Excess Construct (infra with bottom corner missing)
    Parts.append([[-1, 1, 16], 3, [[0, 0, 1], [0, 1, 8], [-1, 1, 15]], [10, 110, 10]]) #66285
    #Joe Costco (2x2 with exit in line)
    Parts.append([[0,1,10,2],0,[[0,0,1],[-1,1,9],[-1,0,1],[0,1,9]],[16, 79, 91]]) #345
    #Qwerty Coal Plant (blob)
    Parts.append([[-2, 0, 14, 2], 0, [[0, 0, 1], [-1, 0, 7], [0, 1, 1], [-2, 0, 13], [-1, 1, 7]], [51, 13, 73]]) #6619
    #EvolWeapon Countryside (reverse badlands)
    Parts.append([[-1, 0, 10,2], 3, [[0, 0, 1], [-1, 0, 1]], [161, 178, 93]]) #6765
    #Andy Odd L (eotl but lengths are swapped)
    Parts.append([[-2, 1, 23,4], 3, [[0, 0, 1], [0, 1, 8], [-1, 1, 15], [-2, 1, 22]], [72,124,91]]) #66285
    #Canyon Fork
    Parts.append([[-2, -2, 34, 4], 0, [[0, 0, 1], [-1, 0, 9], [-1, -1, 17], [-1, -2, 25], [-2, -2, 33]], [110, 210, 210]])
    #FresnoSnubber Potomac Trough (eotl)
    Parts.append([[-1, 2, 18, 3], 3, [[0, 0, 1], [0, 1, 7], [0, 2, 13], [-1, 2, 17]], [120,200,60]]) #89455
    #Fuel Dixon (strange snake)
    Parts.append([[-3, -1, 26, 4], 3, [[0, 0, 1], [-1, 0, 7], [-2, 0, 13], [-3, 0, 19], [-3, -1, 25]], [110, 110, 110]]) #82997

    #"""
    """
    ### ISSUED - NOT TAKEN
    #Potential #9 2x2 horeshoe curve
    Parts.append([[1,0,26,4],2,[[0,0,1],[1,0,9],[0,1,17],[1,1,25]],[156, 153, 214]]) #416
    Parts.append([[-1, 1, 10], 0, [[0, 0, 1], [0, 1, 1], [-1, 1, 1]], [45, 45, 45]]) #73854
    Parts.append([[1, 1, 10], 0, [[0, 0, 1], [0, 1, 1], [1, 1, 1]], [210, 110, 210]]) #75933
    Parts.append([[-2, 1, 14, 3], 3, [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, 1, 1]], [110, 210, 10]]) #298544
    Parts.append([[-1, 2, 14, 3], 3, [[0, 0, 1], [-1, 0, 1], [-1, 1, 1], [-1, 2, 1]], [10, 10, 210]]) #312740
    #mirrored anubis junction
    Parts.append([[1, -3, 17, 4], 1, [[0, 0, 1], [1, 0, 1], [1, -1, 1], [1, -2, 1], [1, -3, 1]], [40, 10, 10]]) #89455
    Parts.append([[2, 0, 10, 2], 2, [[0, 0, 1], [1, 0, 5], [2, 0, 9]], [10, 110, 10]]) #3001
    Parts.append([[1, 1, 10, 2], 2, [[0, 0, 1], [0, 1, 1], [1, 1, 1]], [110, 210, 210]]) #3074
    Parts.append([[1, -1, 10, 2], 2, [[0, 0, 1], [1, 0, 1], [1, -1, 1]], [110, 10, 110]]) #3086
    Parts.append([[-2, 0, 10, 2], 0, [[0, 0, 1], [-1, 0, 1], [-2, 0, 1]], [10, 110, 110]]) #3093
    Parts.append([[-1, 1, 10, 2], 0, [[0, 0, 1], [-1, 0, 1], [-1, 1, 1]], [110, 210, 110]]) #3453
    Parts.append([[-2, 0, 10, 2], 2, [[0, 0, 1], [-1, 0, 1], [-2, 0, 1]], [210, 110, 110]]) #4067
    Parts.append([[2, 0, 10, 2], 0, [[0, 0, 1], [1, 0, 1], [2, 0, 1]], [110, 10, 10]]) #4664
    Parts.append([[-1, 1, 10, 2], 3, [[0, 0, 1], [-1, 0, 1], [-1, 1, 1]], [110, 10, 210]]) #5462

    #"""

    ShowParts = 0

    Possible = math.factorial(len(Parts))

    listoflists = []
    Centrality = 0.3
    filled = 0
    Flex = 1
    if See:
        Flex = 0
    FindTot = 100

    Found = 0

    Lenparts = len(Parts) - (Flex + 1)

    if ShowParts:
        FindTot = 0

    ### Fix Grade system - levels off all the modules to the same standard
    # todo: make it work for modules fresh off the generator
    FixGrade = 0
    if FixGrade == 1:

        for entrant in Parts:
            maindat = entrant[0]
            maindat[2] = (maindat[3] - 1) * 5 + 2

            for bloc in entrant[2]:
                bloc[2] = 1

    # @profile
    def recurslist(done, todo):

        global Found

        if Found < FindTot:

            if (
                len(done) > Lenparts
            ):  # is the string of modules long enough to be logged?

                S = scorer(done)

                Ot = [XP, XN, YP, YN, done, round(S, 2)]
                # if(See == 1):
                # print(Ot)

                listoflists.append(Ot)

                if See:
                    Found = (
                        Found + 1
                    )  ##########################################################

            tod2 = []

            for L in todo:

                tod2.insert(random.randint(0, len(tod2)), L)

            for L in tod2:

                revertdata = placepart(
                    Loc, Dir, L
                )  # data encodes what has changed and what needs to be done to reverse it

                if len(revertdata) != 0:

                    D1 = done[:]
                    D1.append(L)
                    D2 = todo[:]
                    D2.remove(L)
                    recurslist(
                        D1, D2
                    )  # make 2 new arrays to reflect updated part usage, and explore deeper
                    back(
                        Loc, Dir, L, revertdata
                    )  # then once you're done exploring, revert back to the state before you placed the part

    Loc = [
        Squares - 1,
        Squares - 2,
        0,
    ]  # one below the center of the grid area, given the grid area is 2 * squares minus one (3 blocks = 5x5 grid)
    Dir = 0  # should be 0 ie pointing up

    XP = Squares - 1
    XN = Squares - 1
    YP = Squares - 1
    YN = (
        Squares - 2
    )  # fyi this is because the space you start on, while not initially containing a block, should count towards the bounding box so the start doesn't point off the map

    grid[Loc[0]][Loc[1]].append(-2)

    recurslist([], list(range(len(Parts))))

    if not See:

        print("do " + str(len(listoflists)))
        good.append(
            [
                len(listoflists),
                "Parts.append(" + str(Testpart) + ") #" + str(len(listoflists)),
            ]
        )

        listoflists = []

    elif See:

        print(len(listoflists))


print("done!")

good.sort()

for E in good:  # prnter for generating shapes
    print(E[1])

if len(Combos) <= 1:

    """recursive arrangement checker pseudocode

    have the current board state + a list of possible choices for this branch
    for every option in the list:
        if block can be placed there, place it, update the board, and explore deeper
        if it cannot be placed and the depth is below 5, snapshot the entry.

    after completing every option, return up 1 level, erase this piece, and continue
    """

    def SS(l):  # special sort - sort to 6th entry
        return l[5]

    listoflists.sort(key=SS, reverse=True)

    #
    Scores = []
    for x in range(len(Parts)):

        Scores.append([0, x])

    for new in listoflists:

        for ar23 in new[4]:

            Scores[ar23][0] = Scores[ar23][0] + 1

    Scores.sort()
    print(Scores)

    for ar4 in Scores:

        listoflists.insert(0, [0, 4, 0, 4, [ar4[1]]])

    T = 0

    Pen.clear()

    ### Number of sub-screens per screen
    Superscale = 3  #

    if ShowParts:
        Superscale = math.ceil(math.pow(len(listoflists), 0.5))

    # Draw the info to the screen while pathing
    Draw = 1

    Squares = Length * Superscale
    Inset = 1

    grid = []

    Scale = 40 / (math.pow(Superscale, 0.5))
    Fore = 0.45

    Pen.penup()
    for x in range(Squares):
        grid = grid + [[]]

        if x % Length == (Length - 1):

            Pen.goto(-ScSz + ((ScSz * 2) * (x + 1)) / Squares, -ScSz)
            Pen.pendown()
            Pen.goto(-ScSz + ((ScSz * 2) * (x + 1)) / Squares, ScSz)
            Pen.penup()

            Pen.goto(-ScSz, -ScSz + ((ScSz * 2) * (x + 1)) / Squares)
            Pen.pendown()
            Pen.goto(+ScSz, -ScSz + ((ScSz * 2) * (x + 1)) / Squares)
            Pen.penup()

        for y in range(Squares):
            grid[x].append(-1)

    for harg in listoflists:

        BX = harg[1]  # minimum X value, align to bottom left corner
        BY = harg[3]  # minimum Y value

        Loc = [
            BX + ((T % Superscale) * Length),
            BY + (math.floor(T / Superscale) * Length),
            0,
        ]
        Dir = 0

        T = T + 1

        turtle.update()

    Draw = 1

    T = 0
    import keyboard

    Page = 0
    PerPage = Superscale * Superscale
    PageTot = math.ceil(len(listoflists) / PerPage)

    # somehow make the first page display automatically + make "space" return to page 0.

    while True:
        # Wait for the next event.
        event = keyboard.read_event()
        if event.event_type == keyboard.KEY_DOWN and event.name == "]":

            Page = (Page + 1) % PageTot
            # T = (T+(Superscale*Superscale))%len(listoflists)

        elif event.event_type == keyboard.KEY_DOWN and event.name == "[":

            Page = (Page - 1) % PageTot
            # T = (T-(Superscale*Superscale))%len(listoflists)

        if (event.event_type == keyboard.KEY_DOWN) and (
            event.name == "[" or event.name == "]"
        ):
            Pen.clear()

            for R in range(PerPage):

                Entry = (Page) * PerPage + R

                if Entry < len(listoflists):

                    harg = listoflists[Entry]
                    #
                    SX = -harg[1] + 5 + (R % Superscale) * 8.5
                    SY = (
                        -harg[3]
                        + 5
                        + ((Superscale - 1) - math.floor(R / Superscale)) * 8.5
                    )
                    dat = harg[4]

                    Loc = [SX, SY, 0]
                    Dir = 0

                    for en in dat:

                        placepart(Loc, Dir, en)

            turtle.update()

input()
