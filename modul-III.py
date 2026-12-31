import random, copy, time, turtle, math, keyboard, cProfile, colorsys

from alive_progress import alive_bar
import time


### Turtle and Screen Setup


Isolate = []
Hot = []
Cold = []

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
def drawfill(x, y, rgb, z):

    if DrawFill:

        xmod = x + 1
        ymod = y + 1

        Inset = ((z + 50) / (20 * (Squares / 8))) + 1

        Pen.penup()
        Pen.fillcolor(rgb[0], rgb[1], rgb[2])
        Pen.color(rgb[0], rgb[1], rgb[2])
        Pen.begin_fill()
        Pen.goto(
            -ScSz + ((ScSz * 2) * (xmod)) / Squares + Inset,
            -ScSz + ((ScSz * 2) * (ymod)) / Squares + Inset,
        )
        Pen.pendown()
        Pen.goto(
            -ScSz + ((ScSz * 2) * (xmod)) / Squares + Inset,
            -ScSz + ((ScSz * 2) * (ymod + 1)) / Squares - Inset,
        )
        Pen.goto(
            -ScSz + ((ScSz * 2) * (xmod + 1)) / Squares - Inset,
            -ScSz + ((ScSz * 2) * (ymod + 1)) / Squares - Inset,
        )
        Pen.goto(
            -ScSz + ((ScSz * 2) * (xmod + 1)) / Squares - Inset,
            -ScSz + ((ScSz * 2) * (ymod)) / Squares + Inset,
        )
        Pen.goto(
            -ScSz + ((ScSz * 2) * (xmod)) / Squares + Inset,
            -ScSz + ((ScSz * 2) * (ymod)) / Squares + Inset,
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


# mechanism for drawing lines
def drawlines(initialpos, initialdir, linelist, endpos, enddir):

    if DrawLines:

        data1 = remapper(initialdir, [0, -0.5])
        data2 = remapper(enddir, [0, -0.5])

        for entry in linelist:
            if entry == "start":
                lineToDraw.append(
                    [initialpos[0] + data1[0] + 1.5, initialpos[1] + data1[1] + 1.5]
                )
            elif entry == "end":
                lineToDraw.append(
                    [endpos[0] + data2[0] + 1.5, endpos[1] + data2[1] + 1.5]
                )
            elif entry == "none":
                lineToDraw.append("none")
            else:

                data3 = remapper(initialdir, [entry[0], entry[1] - 0.5])
                newx = initialpos[0] + data3[0] + 1.5
                newy = initialpos[1] + data3[1] + 1.5
                lineToDraw.append([newx, newy])


### draw an arrow
def arrow(L, D, C):

    if DrawArrows:
        x = L[0] + 1
        y = L[1] + 1
        # ['blf', 'ice', 'fec', 'platte', 'scy', 'eol', 'rvi', 'blackice', 'apc', 'epic', 'spdaylight', 'nby', 'gyi', 'cut', 'hag', 'bus']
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
    global XP, XN, YP, YN

    Part = Parts[PID]

    if PID == "special":

        Dir = Part[1][4]
        Loc = [Part[1][0], Part[1][1], Part[1][2]]

    else:

        Dir = (D - Part[0][0][4]) % 4  # revert direction

        final = remapper(Dir, Part[0][0])
        Loc = [
            L[0] - final[0],
            L[1] - final[1],
            Loc[2] - Part[0][0][2],
        ]  # Revert the current head location to the beginning of this part

        Box = dat[0]
        dat.pop(0)

        XP = Box[0]
        XN = Box[1]
        YP = Box[2]
        YN = Box[3]

        for en in dat:  # remove the module's footprint from the grid

            grid[en[0]][en[1]].pop(-1)


def reverse(Part):

    NewDirection = -Part[0][0][4] % 4
    final = remapper(NewDirection, [Part[0][0][0], Part[0][0][1] - 1])

    NewEndpoint = [[final[0], final[1], -Part[0][0][2], Part[0][0][3], NewDirection]]
    NEX = final[0]
    NEY = final[1]

    blocks = []

    for entry in Part[1]:

        Grade = entry[2]
        todo = []

        if Part[0][0][4] == 0:
            todo = [NEX - entry[0], NEY - entry[1], Grade]  # ,
        elif Part[0][0][4] == 1:
            todo = [NEX + entry[1], NEY - entry[0], Grade]
        elif Part[0][0][4] == 2:
            todo = [NEX + entry[0], NEY + entry[1], Grade]
        else:
            todo = [NEX - entry[1], NEY + entry[0], Grade]

        blocks.append(todo)

    return [NewEndpoint, blocks, Part[2]]


def reverseLine(LineName):

    PartEdit = Parts[LineName]

    NEX = PartEdit[0][0][0]
    NEY = PartEdit[0][0][1]

    blocks = []
    Rot = PartEdit[0][0][4]

    for entry in Lines[LineName]:

        todo = []

        if entry == "start":
            todo = "end"
        elif entry == "end":
            todo = "start"
        elif entry == "none":
            todo = "none"
        else:
            if Rot == 0:
                todo = [NEX - entry[0], NEY - entry[1] + 1]  # ,
            elif Rot == 3:
                todo = [NEY - entry[1] + 0.5, -NEX + entry[0] + 0.5]  # ,'''
            elif Rot == 1:
                todo = [-NEY + entry[1] - 0.5, NEX - entry[0] + 0.5]
            elif Rot == 2:
                todo = [-NEY + entry[0], -NEX + entry[1]]  # ,

        blocks.insert(0, todo)

    return blocks


# [[-3, 2,17,6,3], [[0, 0, 1], [0, 1, 4], [0, 2, 7], [-1, 2, 10], [-2, 2, 13], [-3, 2, 16]], [163, 56, 75]]

# Exits = dict()
# Exits["wye not current"] = 0
# Exits["branch too short"] = 0
# Exits["end branch too short"] = 0
# Exits["special prev not staging"] = 0
# Exits["hag after wye"] = 0
# Exits["hag before wye"] = 0
# Exits["blf requirement"] = 0
# Exits["cld requirement"] = 0
# Exits["wye branch 1 length"] = 0
# Exits["gyi requirement"] = 0
# Exits["gyi occupancy"] = 0
# Exits["rvi requirement"] = 0
# Exits["rvi occupancy"] = 0
# Exits["mau occupancy"] = 0
# Exits["staging before wye"] = 0
# Exits["staging occupancy"] = 0
# Exits["reverse"] = 0
# Exits["antiverse"] = 0
# Exits["first staging"] = 0
# Exits["branch occupancy"] = 0
# Exits["gyi check"] = 0
# Exits["rvi check"] = 0
# Exits["doublespace wye"] = 0
# Exits["final branch length"] = 0
# Exits["clear"] = 0
# Exits["branch consolidation"] = 0
# Exits["branch conclusion"] = 0


def rules(PID, Current):

    Length = len(Current)
    if Length > 0:
        Last = Current[-1]
    else:
        if PID.split("-")[0] not in Staging:
            # Exits["first staging"] += math.factorial(PossibleParts-Length)
            return 0
        Last = ""

    if Length > 1:
        SecondToLast = Current[-2]
    else:
        SecondToLast = ""

    ThisModule = PID.split("-")[0]
    LastModule = Last.split("-")[0]
    SecondToLastModule = SecondToLast.split("-")[0]

    if ZoneLength != 0 and Length > 0:
        if (LastModule in Zone) & (ZoneCount < ZoneLength):
            if ThisModule not in Zone:
                # Exits["branch occupancy"] += math.factorial(PossibleParts-Length)
                return 0

    match ThisModule:
        case "special":
            if "wye" not in Current:
                # Exits["wye not current"] += math.factorial(PossibleParts-Length)
                return 0
            elif Current.index("wye") >= (Length - MinimumBranchLength):
                # Exits["branch too short"] += math.factorial(PossibleParts-Length)
                return 0
            # elif Length >= (TrueCount-(MinimumBranchLength-1)):
            # Exits["end branch too short"] += math.factorial(PossibleParts-Length)
            # return 0
            elif LastModule not in Staging:
                # Exits["special prev not staging"] += math.factorial(PossibleParts-Length)
                return 0

        case "wye":
            if Length < (MinimumBranchLength):
                # Exits["wye branch 1 length"] += math.factorial(PossibleParts-Length)
                return 0

    if PID == "hag":
        if "wye" in Current:
            # Exits["hag after wye"] += math.factorial(PossibleParts-Length)
            return 0
    elif PID == "hag-reverse":
        if "wye" not in Current:
            # Exits["hag before wye"] += math.factorial(PossibleParts-Length)
            return 0

    if (ThisModule in Isolate) and (
        (LastModule in Isolate)
        or (SecondToLastModule in Isolate)
        or (LastModule in Staging)
        or (SecondToLastModule in Staging)
    ):
        return 0

    if ThisModule in Staging:

        if (LastModule in Isolate) or (SecondToLastModule in Isolate):
            return 0

        if Length > 0:
            # (Length <= LenParts) &
            if Wye & ("wye" not in Current):
                # Exits["staging before wye"] += math.factorial(PossibleParts-Length)
                return 0

    if ThisModule in Zone:
        if (LastModule not in Breaks) and (LastModule not in Zone) and ZoneLength != 0:
            return 0

    if (LastModule in Zone) and (ZoneCount >= ZoneLength) and (ZoneLength != 0):
        if (ThisModule not in Breaks) and (ThisModule not in Zone):
            return 0

    if (LastModule in Hot) and (ThisModule in Cold):
        return 0
    if (LastModule in Cold) and (ThisModule in Hot):
        return 0

        # Exits["branch conclusion"] += math.factorial(PossibleParts-Length)
    # if(Length == (TrueCount-(MinimumBranchLength*2-1)+1)) & ("wye" not in Current) & Wye:
    # Exits["doublespace wye"] += math.factorial(PossibleParts-Length)
    # return 0
    # elif(Length == (TrueCount-(MinimumBranchLength-1)+1)) & ("special" not in Current) & Wye:
    # Exits["final branch length"] += math.factorial(PossibleParts-Length)
    # return 0
    """if(Length == math.ceil(LenParts*0.75+1)):
        if ("gyi" not in Current) & ("gyi-reverse" not in Current):
            #Exits["gyi check"] += math.factorial(PossibleParts-Length)
            return 0
        if ("rvi" not in Current) & ("rvi-reverse" not in Current):
            #Exits["rvi check"] += math.factorial(PossibleParts-Length)
            return 0"""

    # Exits["clear"] += 1
    return 1


Length = 8
Squares = Length * 1  # size of the grid

grid = []  # initialize grid entity

for x in range(Squares * 2 - 1):

    grid = grid + [[]]

    for y in range(Squares * 2 - 1):
        grid[x].append([-100000000])

"""
def combiner(Y):

    LL = [0,-1,0]
    LD = 0
    Len = 0
    Final = []
    LH = 0

    for T in Y:

        for Block in T[2]:

            B1 = remapper(LD,Block)
            B1.append(Block[2]+LH)
            Fin = []

            for X in range(3):
                Fin.append(B1[X]+LL[X])


            Final.append(Fin)

        DirDat = remapper(LD,T[0])
        DirDat.append(T[0][2])

        #print(T[0],DirDat)

        for X in range(3):
            LL[X] = LL[X] + DirDat[X]

        LD = (LD + T[1])%4


        Len = Len + T[0][3]
        LH = LH + T[0][2]

    LL.append(Len)

    End = [LL,LD,Final,Y[0][3]]
    return End

"""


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


SX = SY = 0


def placepart(L, D, PID):

    # L = current location
    # D = current direction
    # PID = part you're trying to place there

    global Loc
    global Dir
    global Draw
    global XP, XN, YP, YN
    global MaxX, MaxY, MinX, MinY

    Part = Parts[PID]
    record = []

    if "special" in PID:

        Parts[PID][1] = [Loc[0], Loc[1], Loc[2], 0, Dir]

        record = [[XP, XN, YP, YN]]

        Loc = [Part[0][0][0], Part[0][0][1], Part[0][0][2]]
        Dir = Part[0][0][4]

    else:

        tofill = []

        MaxX = XP
        MaxY = YP
        MinX = XN
        MinY = YN

        try:
            (Part[0][1] == 0)

            Add = remapper(D, Part[0][1])
            Add2 = remapper((D + Part[0][1][4]) % 4, [0, 0])

            TestLocX = L[0] + Add[0] + Add2[0]
            TestLocY = L[1] + Add[1] + Add2[1]

            if not checkSpot(TestLocX, TestLocY, L[2] + Part[0][1][2]):
                return []
        except:
            # do nothing lol
            """"""

        for block in Part[1]:

            rot = remapper(D, block)
            potx = L[0] + rot[0]
            poty = L[1] + rot[1]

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

            record.append([en[0], en[1]])
            grid[en[0]][en[1]].append(en[2])

        # update the global values to reflect the new position
        final = remapper(D, Part[0][0])
        Loc = [L[0] + final[0], L[1] + final[1], Loc[2] + Part[0][0][2]]
        Dir = (D + Part[0][0][4]) % 4

        if PID == "wye":

            final = remapper(D, Part[0][1])
            Parts["special"][0][0] = [
                L[0] + final[0],
                L[1] + final[1],
                Loc[2] + Part[0][1][2],
                0,
                (D + Part[0][1][4]) % 4,
            ]

    return record


def drawpart(L, D, PID):

    # L = current location
    # D = current direction
    # PID = part you're trying to place there

    global Loc
    global Dir
    global Draw

    Part = Parts[PID]

    if "special" in PID:

        Parts[PID][1] = [Loc[0], Loc[1], Loc[2], 0, Dir]

        if Draw:
            Xoffset = SX - (7)
            Yoffset = SY - (6)

        Loc = [Xoffset + Part[0][0][0], Yoffset + Part[0][0][1], Part[0][0][2]]
        Dir = Part[0][0][4]

    else:

        tofill = []

        MaxX = XP
        MaxY = YP
        MinX = XN
        MinY = YN

        for block in Part[1]:

            rot = remapper(D, block)
            potx = L[0] + rot[0]
            poty = L[1] + rot[1]

            tofill.append([potx, poty, L[2] + block[2]])

        for en in tofill:

            drawfill(en[0], en[1], Part[2], en[2])

        # update the global values to reflect the new position
        final = remapper(D, Part[0][0])
        Loc = [L[0] + final[0], L[1] + final[1], Loc[2] + Part[0][0][2]]
        Dir = (D + Part[0][0][4]) % 4

        if PID == "wye":

            if Draw:
                Xoffset = SX - (7)
                Yoffset = SY - (6)
            else:
                Xoffset = Yoffset = 0

            final = remapper(D, Part[0][1])
            Parts["special"][0][0] = [
                -Xoffset + L[0] + final[0],
                -Yoffset + L[1] + final[1],
                Loc[2] + Part[0][1][2],
                0,
                (D + Part[0][1][4]) % 4,
            ]

        arrow([Loc[0], Loc[1]], Dir, Part[2])

        if len(Lines.get(PID, [])) != 0:

            drawlines(L, D, Lines[PID], Loc, Dir)
            lineToDraw.append("none")


Parts = dict()

ZoneCount = 0

Draw = 0  # while the pathing is running, don't draw the modules

Blocks = 1  # number of blocks to attempt to place during the generating process (total number of blocsk will be this + 1)
NonMain = (
    0  # number of "extra" blocks that don't have to be on the mainline of the module
)
UniqueIdent = 0
Used = dict()
Used[(0, 0)] = 1
Grade = 3

good = []


Combos = dict()


def revtype(S):

    if "reverse" in S:
        return S.split("-")[0]
    else:
        return S + "-reverse"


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

    global UniqueIdent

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

                            Combos[str(UniqueIdent)] = [
                                [
                                    [
                                        square[0],
                                        square[1],
                                        (Blocks) * Grade + 2,
                                        (abs(square[0]) + abs(square[1])) + 1,
                                        x,
                                    ]
                                ],
                                convert(U),
                                crt(),
                            ]
                            UniqueIdent += 1


# Parts["rvi"] = [[[-2, 0, 12,3, 3]], [[0, 0, 1], [-1, 0, 6], [-2, 0, 11]], [40,150,70]]
def scorer(input):

    return 41

    Scr = Length = len(input)
    Indexes = dict()
    for Module in input:
        Indexes[Module] = input.index(Module)

    if "rvi" in input:
        Scr = Scr + Length / 2 - abs(Length / 2 - Indexes["rvi"])

    if ("scy" in input) & ("gyi" in input):

        Scr = Scr + Indexes["scy"] - Indexes["gyi"]

        if (
            (Indexes["scy"] == 1)
            | (Indexes["scy"] == 0)
            | (Indexes["scy"] == (Length - 2))
            | (Indexes["scy"] == (Length - 1))
        ):
            return -100
        if (
            (Indexes["gyi"] == 1)
            | (Indexes["gyi"] == 0)
            | (Indexes["gyi"] == (Length - 2))
            | (Indexes["gyi"] == (Length - 1))
        ):
            return -100

    Essentials = ["scy", "gyi", "hag"]  # ,"jip"

    for Y1 in Essentials:
        if not (Y1 in input):
            return -100
    """
    if "jip" in input:
        if Indexes["jip"] != 0:
            return -100"""

    Ending = ["sea", "itt", "blc", "hag"]

    Flag = 0
    for Y1 in Ending:
        if Y1 in input:
            if Indexes[Y1] == Length - 1:
                Flag = 1

    if Flag == 0:
        return -100

    return Scr


##############################################################################################################################################################
##############################################################################################################################################################
##############################################################################################################################################################

Height = 115  # ALWAYS MUST BE 115 IN REAL SCENARIOS

See = 1
ShowParts = 1
ViewCombos = 0

MinOverallLength = -4
# negative means relative to the total possible size, positive is absolute

TotalCombinations = 25
ExtraScan = 0

ZoneLength = 1

Wye = 0
MinimumBranchLength = 2
Reverse = 0

TestRotations = 0
DrawLines = 1
DrawFill = 1
DrawArrows = 0

Major_Modules = ["gyi", "rvi"]

##############################################################################################################################################################
##############################################################################################################################################################
##############################################################################################################################################################

if not See:

    generator(Used, Blocks + NonMain)
    for x in Combos.items():
        print(x)
    #'''

    """

    Combos["t24"] = [[[0, 2, 10, 3, 3]], [[0, 0, 1], [0, 1, 1], [0, 2, 1]], [110, 210, 10]] #845
    Combos["t25"] = [[[-1, 1, 10, 3, 3]], [[0, 0, 1], [0, 1, 1], [-1, 1, 1]], [10, 110, 10]] #887
    Combos["t26"] = [[[-2, 0, 10, 3, 3]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1]], [10, 210, 110]] #1000
    #"""

else:

    Combos = [1]

TimeInterlock = 0

for Testpart in Combos:

    Exit = 0

    Parts = dict()
    if not See:
        Parts["one"] = Combos[Testpart]

    print(Parts)

    Lines = dict()

    Lines["cut"] = ["start", "end"]
    Lines["epic"] = ["start", "end", [-0.3, 1.5], [-0.3, 0.5], "start"]
    Lines["apc"] = ["start", [0.2, 1.25], "end"]
    Lines["blf"] = ["start", [-0.2, 1.25], "end"]
    Lines["cpm"] = ["start", [-0.1, 0.5], [-0.1, 2.25], [-0.2, 2.5], "end"]
    Lines["rvi"] = ["start", [-0.5, 0.5], "end", "none", [-0.3, 0.9], [-1.8, 0.1]]
    Lines["eol"] = [
        "start",
        [-0.1, 0.2],
        [-0.1 + 0.2, 2.5 - 0.1 - 0.2],
        [-0.1 - 0.5, 2.5 - 0.1],
        [-1, 2.5],
        "end",
        "none",
        [-1, 2.5],
        [0.1 - 0.5, 2.5 + 0.1],
        [0.1 + 0.2, 2.5 + 0.1 - 0.2],
        [0.1, 0.2],
        "start",
    ]
    Lines["hag"] = ["start", [-0.5, 0.7], [-4, 0.7], "end"]
    Lines["blackice"] = ["start", "end"]
    Lines["fec"] = ["start", "end"]
    Lines["cld"] = ["start", [-0.1, 1.75], [0.75, 1.5], "end"]
    Lines["bub"] = ["start", [0.2, 3.25], "end"]
    Lines["tcm"] = ["start", [0.2, 1.7], [-1.3, 0.3], "end"]
    Lines["nby"] = ["start", [0.4, 3], "end", [-0.4, 0.2]]
    Lines["spdaylight"] = [
        "start",
        [-0.1, 0.2],
        [-0.1 + 0.2, 2.5 - 0.1 - 0.2],
        [-0.1 - 0.4, 2.5 - 0.1],
        "end",
        [0.1 - 0.4, 2.5 + 0.1],
        [0.1 + 0.2, 2.5 + 0.1 - 0.2],
        [0.1, 0.2],
        "start",
    ]
    Lines["gyi"] = [
        "start",
        [0, 2],
        [-0.5, 2.5],
        "end",
        "none",
        [-1, 2.5],
        [0, 2.75],
        [0.25, 2.5],
        [0.25, 0.25],
        "none",
        "start",
        [-0.25, 1],
        [-0.25, 2],
        [-0.5, 2.25],
        [-1.5, 2.25],
    ]
    Lines["inter"] = ["start", [0.6, 0.5], [3, 0.3], "end"]
    Lines["bus"] = ["start", [-0.5, 0.5], [-2.5, 0.5]]
    Lines["ice"] = ["start", [0.6, 0.5], [3, 0.3]]
    Lines["wye"] = [
        "start",
        [0, 0.8],
        [-0.3, 1.5],
        [-1.5, 1.5],
        [1.5, 1.5],
        [0.3, 1.5],
        [0, 0.8],
    ]
    Lines["pain"] = ["start", [0.25, 1.5], [-1.25, 1.5], "end"]
    Lines["spp"] = ["start", [0, 0.25], [-1, 1.25], "end"]
    Lines["mco"] = ["start", [-0.25, 0.5], [-1, 1.5], [-1.5, 1.5], "end"]
    Lines["ipm"] = ["start", [0.5, 0.8], "end"]
    Lines["s1"] = ["start", [0.5, 0.5], [2.5, 0.5]]
    Lines["platte"] = ["start", [0, 2.5]]
    Lines["scy"] = [
        "start",
        [-0.25, 1.1],
        [-3, 1.25],
        "end",
        [-3, 1.75],
        [-0.5, 1.75],
        [0.25, 1],
        "start",
    ]
    Lines["bmz"] = ["start", [-0.5, 1], [0.5, 1.5], "end"]

    """
        Parts["6bsaved"] = [[[-3, -2, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, -1, 1], [-2, -2, 1], [-3, -2, 1]], [110, 210, 10]]
        Parts["6b23"] = [[[3, -2, 17, 6, 1]], [[0, 0, 1], [1, 0, 1], [2, 0, 1], [3, 0, 1], [3, -1, 1], [3, -2, 1]], [10, 210, 210]] #29086
        Parts["6b315"] = [[[-3, 2, 17, 6, 3]], [[0, 0, 1], [0, 1, 1], [0, 2, 1], [-1, 2, 1], [-2, 2, 1], [-3, 2, 1]], [110, 10, 210]] #30208
        Parts["6b145"] = [[[-4, 1, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, 1, 1], [-3, 1, 1], [-4, 1, 1]], [210, 10, 110]] #30776
        Parts["6b171"] = [[[-2, -3, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, -1, 1], [-2, -2, 1], [-2, -3, 1]], [110, 10, 110]] #31249
        Parts["6b132"] = [[[-3, 2, 17, 6, 1]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-3, 0, 1], [-3, 1, 1], [-3, 2, 1]], [110, 210, 210]] #31275
        Parts["6b217"] = [[[-2, -3, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-2, -1, 1], [-2, -2, 1], [-2, -3, 1]], [210, 10, 10]] #32048
        Parts["6b224"] = [[[-2, -3, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-1, -2, 1], [-2, -2, 1], [-2, -3, 1]], [10, 10, 110]] #32906
        Parts["6b147"] = [[[-3, 2, 17, 6, 1]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, 1, 1], [-3, 1, 1], [-3, 2, 1]], [110, 110, 110]] #33195
        Parts["6b269"] = [[[-3, 2, 17, 6, 1]], [[0, 0, 1], [0, 1, 1], [-1, 1, 1], [-2, 1, 1], [-3, 1, 1], [-3, 2, 1]], [10, 10, 10]] #33480
        Parts["6b228"] = [[[-2, -3, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-1, -2, 1], [-1, -3, 1], [-2, -3, 1]], [110, 110, 110]] #33574
        Parts["6b177"] = [[[-3, 2, 17, 6, 1]], [[0, 0, 1], [-1, 0, 1], [-1, 1, 1], [-2, 1, 1], [-3, 1, 1], [-3, 2, 1]], [110, 210, 110]] #33658
        Parts["6b231"] = [[[-1, -4, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-1, -2, 1], [-1, -3, 1], [-1, -4, 1]], [110, 210, 110]] #36166
        Parts["6b106"] = [[[2, -3, 17, 6, 1]], [[0, 0, 1], [1, 0, 1], [1, -1, 1], [1, -2, 1], [2, -2, 1], [2, -3, 1]], [210, 210, 210]] #37789
        Parts["6b53"] = [[[2, -3, 17, 6, 1]], [[0, 0, 1], [1, 0, 1], [2, 0, 1], [2, -1, 1], [2, -2, 1], [2, -3, 1]], [10, 10, 10]] #39416
        Parts["6b110"] = [[[2, -3, 17, 6, 1]], [[0, 0, 1], [1, 0, 1], [1, -1, 1], [1, -2, 1], [1, -3, 1], [2, -3, 1]], [10, 110, 10]] #39809
        Parts["6b230"] = [[[-1, -4, 17, 6, 2]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-1, -2, 1], [-1, -3, 1], [-1, -4, 1]], [10, 210, 110]] #40163
        Parts["6b99"] = [[[2, -3, 17, 6, 1]], [[0, 0, 1], [1, 0, 1], [1, -1, 1], [2, -1, 1], [2, -2, 1], [2, -3, 1]], [110, 10, 210]] #41873
        Parts["6b267"] = [[[-4, 1, 17, 6, 3]], [[0, 0, 1], [0, 1, 1], [-1, 1, 1], [-2, 1, 1], [-3, 1, 1], [-4, 1, 1]], [110, 210, 210]] #42544
        Parts["6b109"] = [[[2, -3, 17, 6, 0]], [[0, 0, 1], [1, 0, 1], [1, -1, 1], [1, -2, 1], [1, -3, 1], [2, -3, 1]], [210, 10, 10]] #49547
        Parts["6b49"] = [[[3, -2, 17, 6, 0]], [[0, 0, 1], [1, 0, 1], [2, 0, 1], [2, -1, 1], [2, -2, 1], [3, -2, 1]], [210, 110, 210]] #51708
        Parts["6b95"] = [[[3, -2, 17, 6, 0]], [[0, 0, 1], [1, 0, 1], [1, -1, 1], [2, -1, 1], [2, -2, 1], [3, -2, 1]], [10, 210, 110]] #52259
        Parts["6b121"] = [[[-4, 1, 17, 6, 1]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-3, 0, 1], [-4, 0, 1], [-4, 1, 1]], [210, 110, 110]] #53712
        Parts["6b113"] = [[[1, -4, 17, 6, 1]], [[0, 0, 1], [1, 0, 1], [1, -1, 1], [1, -2, 1], [1, -3, 1], [1, -4, 1]], [10, 210, 10]] #64029
        Parts["6b225"] = [[[-2, -3, 17, 6, 0]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-1, -2, 1], [-1, -3, 1], [-2, -3, 1]], [110, 10, 110]] #73102"""
    #
    # Parts["2b8"] = [[[0, 1, 5, 2, 0]], [[0, 0, 1], [0, 1, 1]], [10, 10, 110]] #89023
    # Parts["2b11"] = [[[0, 1, 5, 2, 3]], [[0, 0, 1], [0, 1, 1]], [10, 110, 110]] #105330
    # Parts["2b7"] = [[[-1, 0, 5, 2, 3]], [[0, 0, 1], [-1, 0, 1]], [210, 210, 10]] #120484

    ### BLANKS NOT TAKEN

    # not issued 4 block
    # Parts["4bsqig"] = [[[-2, 1, 14, 4, 3]], [[0, 0, 1], [-1, 0, 1], [-1, 1, 1], [-2, 1, 1]], [210, 110, 110]] #29456
    # basically rvi
    # Parts["3bt26"] = [[[-2, 0, 10, 3, 3]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1]], [10, 210, 110]] #67691
    # basically c17
    # Parts["3bmain2"] = [[[-2,0,12,3,2]],[[0,0,1],[-1,0,6],[-2,0,11]],[150,150,100]]
    # reverse stanford
    # Parts["3brev"] = [[[-1, 1, 10, 3, 0]], [[0, 0, 1], [0, 1, 5], [-1, 1, 9]], [250-110, 250-150, 250-110]] #3453
    # extra blank
    # Parts["4bhook"] = [[[-2, 1, 14, 4, 3]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, 1, 1]], [110, 210, 10]] #29554
    # Parts["4b39"] = [[[-2, 1, 14, 4, 2]], [[0, 0, 1], [-1, 0, 1], [-1, 1, 1], [-2, 1, 1]], [110, 110, 110]] #112921
    # Parts["4b7"] = [[[2, 1, 14, 4, 3]], [[0, 0, 1], [1, 0, 1], [2, 0, 1], [2, 1, 1]], [210, 210, 10]] #115794
    # Parts["4b44"] = [[[-1, 2, 14, 4, 3]], [[0, 0, 1], [-1, 0, 1], [-1, 1, 1], [-1, 2, 1]], [10, 10, 210]] #116178
    # Parts["4b67"] = [[[-1, 2, 14, 4, 3]], [[0, 0, 1], [0, 1, 1], [-1, 1, 1], [-1, 2, 1]], [210, 110, 110]] #124961
    # Parts["4b62"] = [[[-2, 1, 14, 4, 2]], [[0, 0, 1], [0, 1, 1], [-1, 1, 1], [-2, 1, 1]], [10, 10, 110]] #133154
    # Parts["4b28"] = [[[-3, 0, 14, 4, 2]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-3, 0, 1]], [210, 10, 10]] #146076
    # Parts["4b35"] = [[[-2, -1, 14, 4, 2]], [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, -1, 1]], [10, 10, 110]] #146632
    # Parts["4b51"] = [[[-1, -2, 14, 4, 3]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-1, -2, 1]], [110, 210, 210]] #147728
    # Parts["4b74"] = [[[-1, 2, 14, 4, 2]], [[0, 0, 1], [0, 1, 1], [0, 2, 1], [-1, 2, 1]], [10, 110, 210]] #150911
    # Parts["4b47"] = [[[-2, -1, 14, 4, 2]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-2, -1, 1]], [10, 110, 210]] #151836
    # Parts["4b50"] = [[[-1, -2, 14, 4, 2]], [[0, 0, 1], [-1, 0, 1], [-1, -1, 1], [-1, -2, 1]], [10, 210, 210]] #205399
    # epic's log branchline
    # Parts["epiclog"] = [[[0, 1, 8, 4, 0]], [[0, 0, 1], [0, 1, 7], [-1, 0, 7], [-1, 1, 7]], [150,50,30]] #3453
    # Parts["epiclog2"] = [[[0, 0, 2, 0, 0]], [[0, 0, 1], [1, 0, 1], [2, 0, 1]], [150,50,30]] #3453

    ### ISSUED BLANKS
    # Parts["espy"] = [[[-1, 1, 12, 3, 3]], [[0, 0, 1], [0, 1, 6], [-1, 1, 11]], [10, 110, 10]] #59218
    # mausmix dual Yard
    # Parts["mau"] = [[[-3, 0, 10, 4, 3]], [[0, 0, 9], [-1, 0, 12], [-2, 0, 15], [-3, 0, 18]], [10, 110, 10]] #14706
    # industrial blank 1
    # Parts["andy"] = [[[-2, 1, 17, 4, 3]], [[0, 0, 1], [0, 1, 6], [-1, 1, 11], [-2, 1, 16]], [110, 10, 110]] #6132
    # industrial blank 2
    # Parts["laz4"] = [[[-1, 2, 17, 4, 3]], [[0, 0, 1], [0, 1, 6], [0, 2, 11], [-1, 2, 16]], [110, 110, 210]] #5094
    # Laz Excess Construct (infra with bottom corner missing)
    # Parts["laz3"] = [[[-1,1,14,3,3]],[[0, 0, 1], [0, 1, 7], [-1, 1, 13]], [40, 80, 10]] #66285
    # test out 4 me
    # Parts["coyote"] = [[[-1, 1, 10, 3, 3]], [[0, 0, 1], [-1, 0, 5], [-1, 1, 9]], [110, 10, 210]] #5462
    # Ballistic Midwest
    # Parts["bal"] = [[[-1, 3, 22, 5, 3]], [[0, 0, 1], [0, 1, 6], [0, 2, 11], [0, 3, 16], [-1, 3, 21]], [220,170,100]] #12534
    # H0nnerby Ozol Yard
    # Parts["h0n"] = [[[-5,1, 20, 6, 3]], [[0, 0, 1], [0, 1, 4], [-1, 1, 7], [-2, 1, 10], [-3, 1, 13], [-4, 1, 16], [-5, 1, 19]], [255,191,0]] #12534
    # Yukon Module (3x1 pointing left)
    """Parts["ykn"] = [
        [[2, 0, 10, 3, 1]],
        [[0, 0, 1], [1, 0, 1], [2, 0, 1]],
        [192, 229, 60],
    ]  # 4686"""
    # Long Yard Concept
    # Parts["longyard"] = [[[-4, 1, 17, 6, 3]], [[0, 0, 1], [-1, 0, 1], [-1, 1, 1], [-2, 1, 1], [-3, 1, 1], [-4, 1, 1]], [199, 53, 244]] #33245
    """Parts["short"] = [
        [[0, 1, 6, 2, 1]],
        [[0, 0, 1], [0, 1, 1]],
        [242, 72, 150],
    ]"""
    '''
    ### IN PROGRESS
    # Champion Milling (3x1 exit pointing left)
    Parts["cpm"] = [
        [[0, 2, 16, 3, 3]],
        [[0, 0, 1], [0, 1, 8], [0, 2, 15]],
        [200, 180, 170],
    ]  # 4686
    # Espy Fox Interurban
    Parts["inter"] = [
        [[3, 0, 17, 4, 1]],
        [[0, 0, 1], [1, 0, 6], [2, 0, 11], [3, 0, 16]],
        [240, 110, 50],
    ]  # 5462
    # Stanford Paper & Packaging
    Parts["spp"] = [
        [[-1, 1, 10, 3, 0]],
        [[0, 0, 1], [-1, 0, 5], [-1, 1, 9]],
        [110, 210, 110],
    ]  # 3453"""
    # Bubblehead Station
    Parts["bub"] = [
        [[0, 3, 17, 4, 3]],
        [[0, 0, 1], [0, 1, 1], [0, 2, 1], [0, 3, 1]],
        [230, 210, 200],
    ]  # 12534
    # Arctic Staging
    Parts["ice"] = [
        [[0, 0, 1, 4, 2]],
        [[0, 0, 1], [1, 0, 1], [2, 0, 1], [3, 0, 1]],
        [30, 150, 200],
    ]  # 12534
    # Platte Harbor
    Parts["platte"] = [
        [[0, 0, 1, 3, 2]],
        [[0, 0, 1], [0, 1, 1], [0, 2, 1]],
        [70, 93, 120],
    ]  # 12534
    # Blue Mill Zone #7
    Parts["bmz"] = [
        [[1, 1, 10, 3, 2]],
        [[0, 0, 1], [0, 1, 5], [1, 1, 9], [-1, 0, 1], [-1, 1, 1]],
        [100, 80, 40],
    ]  # 4.7k
    # Scythe Yard #8'''
    Parts["scy"] = [
        [[-3, 1, 10, 5, 3]],
        [[0, 0, 1], [0, 1, 4], [-1, 1, 7], [-2, 1, 9], [-3, 1, 9]],
        [170, 170, 100],
    ]
    """# Newburg Yard (4x1)
    Parts["nby"] = [
        [[0, 3, 16 + 7, 2, 0]],
        [[0, 0, 1], [0, 1, 8], [0, 2, 15], [0, 3, 15 + 7]],
        [220, 40, 10],
    ]  # 5458"""

    ### UNSURE - INDUSTRIAL GARBAGE
    # Laz Refinery
    # Parts["mco"] = [[[-2,1,14,4,2]],[[0,0,1],[0,1,4],[-1,0,7],[-1,1,10],[-2,1,13]],[59, 54, 209]] #2.3k
    # Qwerty Iron Pretz\el Mountain
    # Parts["ipm"] = [[[2,0,9,3,1]],[[0,0,1],[1,0,4],[2,0,8]],[255-140,255-73,255-72]] #5.5k
    # TechChris Lumbermill
    # Parts["tcm"] = [[[-1,1,15,4,0]],[[0,0,1],[-1,0,5],[0,1,9],[-1,1,14]],[22, 30, 171]] #7.8k
    # Pain Unknown  #15 (infra but exit is 1 down)
    # Parts["pain"] = [[[-1,0,8,4,3]],[[0,0,1],[-1,0,7],[0,1,3],[-1,1,5]],[220,31,212]] #7.7k
    """
    ### DONE
    # Badlands Freight
    Parts["blf"] = [
        [[0, 1, 6, 2, 1]],
        [[0, 0, 1], [0, 1, 5]],
        [200 - 30, 100, 200 - 30],
    ]
    # Simple 2x1 Module
    Parts["cut"] = [[[0, 1, 7, 2, 0]], [[0, 0, 1], [0, 1, 6]], [220, 100, 60]]
    # cold curve
    Parts["cld"] = [
        [[1, 1, 23, 3, 2]],
        [[0, 0, 1], [0, 1, 12], [1, 1, 22]],
        [140, 240, 240],
    ]  # 3074
    # FEC's module
    Parts["fec"] = [
        [[-2, 0, 12, 3, 0]],
        [[0, 0, 1], [-1, 0, 6], [-2, 0, 11]],
        [10, 110, 110],
    ]  # 3093
    # main 1
    Parts["blackice"] = [
        [[2, 0, 12, 3, 0]],
        [[0, 0, 1], [1, 0, 6], [2, 0, 11]],
        [110, 10, 10],
    ]  # 4664
    # Desert Bus Staging
    Parts["bus"] = [
        [[0, 0, 1, 3, 2]],
        [[0, 0, 1], [-1, 0, 1], [-2, 0, 1]],
        [220, 180, 100],
    ]  # 12534
    # Germany Day of Defeat
    Parts["epic"] = [
        [[0, 2, 16, 3, 0]],
        [[0, 0, 1], [0, 1, 8], [0, 2, 15]],
        [250 - 220, 250 - 90, 250 - 10],
    ]  # 5458
    # SPDaylight Dual main
    Parts["spdaylight"] = [
        [[0, 2, 12, 3, 3]],
        [[0, 0, 1], [0, 1, 6], [0, 2, 11]],
        [110, 210, 10],
    ]  # 63074
    # Alpine Climb #5
    Parts["apc"] = [[[0, 1, 6, 2, 3]], [[0, 0, 1], [0, 1, 5]], [30, 100, 30]]
    # Metal EOTL #12
    Parts["eol"] = [
        [[-1, 2, 17, 4, 3]],
        [[0, 0, 21], [0, 1, 26], [0, 2, 31], [-1, 2, 36]],
        [170, 123, 46],
    ]  # 4.3k
    """
    ### OBSOLETE

    """# Anyone Wonk #16
    Parts["itt"] = [
        [[1, 2, 14, 4, 0]],
        [[0, 0, 1], [0, 1, 5], [0, 2, 9], [1, 2, 14]],
        [101, 60, 82],
    ]  # 4.3k
    # Mag City17 #3
    Parts["c17"] = [
        [[2, 0, 9, 2, 2]],
        [[0, 0, 1], [1, 0, 22], [2, 0, 8]],
        [30, 30, 100],
    ]

    ### REQUIRED
    # Ravine Interchange (3x1 pointing left)
    Parts["rvi"] = [
        [[-2, 0, 12, 3, 3]],
        [[0, 0, 1], [-1, 0, 6], [-2, 0, 11]],
        [40, 150, 70],
    ]  # 4686
    # Goldstone Yard
    Parts["gyi"] = [
        [[-3, 2, 17, 6, 3]],
        [[0, 0, 1], [0, 1, 4], [0, 2, 7], [-1, 2, 10], [-2, 2, 13], [-3, 2, 16]],
        [163, 56, 75],
    ]  # 17233
    # Joe Hagerstown
    Parts["hag"] = [
        [[-4, 0, 22, 5, 3]],
        [[0, 0, 1], [-1, 0, 6], [-2, 0, 11], [-3, 0, 16], [-4, 0, 21]],
        [36, 85, 148],
    ]#'''"""

    Zone = ["pain", "tcm", "ipm", "mco"]
    Hot = ["gyi", "blf", "mms", "bus"]
    Cold = ["eol", "cld", "ice"]
    Isolate = ["rvi", "hag", "gyi", "scy", "nby", "wye", "special"]

    Keys = []
    NoReverse = ["cut", "tcm", "bus", "ice", "blackice", "fec", "epic", "nby", "platte"]
    if Reverse:
        Keys = list(Parts.keys())
        for entry in NoReverse:
            if entry in Keys:
                Keys.remove(entry)

    PossibleParts = len(Parts) + 3 + 2

    if Wye:
        Parts["wye"] = [
            [[1, 1, 0, 4, 1], [-1, 1, 0, 3, 3]],
            [[0, 0, 0], [0, 1, 0], [-1, 1, 0], [1, 1, 0]],
            [0, 191, 255],
        ]

    if MinOverallLength <= 0:
        MinOverallLength += 0
        for entry in Parts.items():
            MinOverallLength += entry[1][0][0][3]

    # Parts["s1"] = [[[0,0,1,3,2]],[[0,0,1],[ 1,0,4],[ 2,0,1]],[220,220,220]]
    # Parts["s2"] = [[[0,0,1,3,2]],[[0,0,1],[-1,0,1],[-2,0,1]],[220,220,220]]
    # Parts["s3"] = [[[0,0,1,3,2]],[[0,0,1],[ 0,1,1],[ 0,2,1]],[220,220,220]]

    Immortal = "s1 s2 s3"
    Breaks = "special wye s1 s2 s3 bus ice rvi rvi-reverse hag hag-reverse platte"
    Staging = "s1 s2 s3 bus ice platte"

    for entrant in Keys:

        Parts[entrant + "-reverse"] = reverse(Parts[entrant])
        if Lines.get(entrant):
            Lines[entrant + "-reverse"] = reverseLine(entrant)

    if Wye:
        Parts["special"] = [[[0, 0, 300, 0, 0]], [], [0, 191, 255]]

    # LenParts = max(len(Parts)-Flex-1-3+3-len(Keys),1)

    # print(LenParts)
    # plus 3 for 3 staging modules, minus 3 for 3 staging modules to pick from

    Possible = math.factorial(len(Parts))

    listoflists = []
    Centrality = 0.3

    if not See:
        TotalCombinations = Possible

    Found = 0

    Graph = []

    for X in range(len(Parts)):
        Graph.append(0)

    Tried = 0
    if ShowParts or ViewCombos:
        TotalCombinations = 0

    """
        ### Fix Grade system - levels off all the modules to the same standard
        #todo: make it work for modules fresh off the generator
        FixGrade = 0
        if FixGrade == 1:

            for entrant in Parts:
                maindat = entrant[0]
                maindat[2] = (maindat[3]-1)*5 + 2

                for bloc in entrant[2]:
                    bloc[2] = 1
        """

    BlockLength = 0

    def log_potential_path(BlockLength, done):

        global Found

        if BlockLength < MinOverallLength:

            return None

        if done[-1] not in Staging:

            return None

        FinalLegLength = len(done) - MinimumBranchLength

        # example:
        # 5 modules, branch length 2
        # 5-2 = 3
        # indexes are 0, 1,2,3,4
        # therefore the index of the "junction" piece must be less than 3

        if Wye == 1 and (
            ("special" not in done) or (done.index("special") >= FinalLegLength)
        ):

            return None

        for Item in Major_Modules:

            if (Item not in done) and (Item + "-reverse" not in done):
                return None

            if Item in done:
                if done.index(Item) > len(done) - 4:
                    return None

            if Item + "-reverse" in done:
                if done.index(Item + "-reverse") > len(done) - 4:
                    return None

        Found += 1

        bar()
        Ot = [XP, XN, YP, YN, done, 1]
        listoflists.append(Ot)
        if See:
            print(
                Ot,
                BlockLength,
                Loc[2],
                round(Loc[2] / BlockLength, 3),
            )

    # @profile
    def recurslist(done, todo):

        global Found
        global Tried
        global ZoneCount
        global Layers
        global Exit
        global Graph
        global BlockLength
        global TimeInterlock

        if Found < TotalCombinations:

            log_potential_path(BlockLength, done)

            Ot = [XP, XN, YP, YN, done, 1]

            for PartIDToPlace in todo:

                Val = rules(PartIDToPlace, done)

                if Val:

                    revertdata = placepart(
                        Loc, Dir, PartIDToPlace
                    )  # data encodes what has changed and what needs to be done to reverse it
                    # bar()
                    # Tried = Tried + 1

                else:
                    revertdata = []

                if revertdata != []:

                    if PartIDToPlace.split("-")[0] in Zone:
                        ZoneCount += 1

                    D1 = done[:]
                    D1.append(PartIDToPlace)
                    D2 = todo[:]

                    if PartIDToPlace not in Immortal:
                        # if(PartIDToPlace in "wye special"):
                        D2.remove(PartIDToPlace)
                        Reversed = revtype(PartIDToPlace)
                        if Reversed in D2:
                            D2.remove(Reversed)  #'''

                    # random.shuffle(D2)

                    Layers += 1
                    BlockLength += Parts[PartIDToPlace][0][0][3]

                    if ExtraScan:
                        #'''
                        Ot = [XP, XN, YP, YN, D1, 1, BlockLength]
                        listoflists.append(Ot)
                        Found = (
                            Found + 1
                        )  ##########################################################
                        # print(BlockLength/YP)
                        bar()  #'''

                    L = len(done)

                    while len(Graph) <= L:
                        Graph.append(0)

                    Graph[L] += 1

                    if Layers % 1000 == 999:
                        if (
                            keyboard.is_pressed("space")
                            & keyboard.is_pressed("shift")
                            & keyboard.is_pressed("tab")
                            & ((TimeInterlock + 1) < time.process_time())
                        ):
                            print("exiting!")
                            Exit = 1
                            TimeInterlock = time.process_time()
                            if Found == 0:
                                Ot = [XP, XN, YP, YN, D1, 1]
                                listoflists.append(Ot)

                    if (
                        Exit == 0
                    ):  # and (L < 150) and (((Loc[2]/BlockLength) > 1.5) or BlockLength < 25):

                        recurslist(
                            D1, D2
                        )  # make 2 new arrays to reflect updated part usage, and explore deeper

                    BlockLength -= Parts[PartIDToPlace][0][0][3]
                    if PartIDToPlace.split("-")[0] in Zone:
                        ZoneCount -= 1

                    back(
                        Loc, Dir, PartIDToPlace, revertdata
                    )  # then once you're done exploring, revert back to the state before you placed the part

                # else:

                # print("failed?")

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

    # grid[Loc[0]][Loc[1]].append(-2) #this was the old system that inserted a bump at the 0,0 position so it wouldn't block it's own staging, but not anymore!

    # RData = placepart(Loc,0,"jip")
    List = list(Parts.keys())

    random.shuffle(List)
    # List = sorted(List)
    List2 = []  # FoundItem[4]
    List2 = List2 + List
    List3 = []
    for Ent in List2:
        if Ent not in List3:
            List3.append(Ent)

    print(List3)

    # I like this layout: 's3', 'spp', 'i14', 'mau', 'blackice', 'gyi', 'cut', 'fec', 'hag', 'main2', 'cld', 'laz3', 'laz4', 'bub', 'wye', 'rvi', 'andy', 'blf', 's1', 'special', 'pain-reverse', 'ipm', 'mco', 's3'

    with alive_bar(TotalCombinations) as bar:

        # print(RData)

        # List.remove("jip")
        Layers = 0
        Exit = 0
        # cProfile.run("recurslist([],List)")
        recurslist([], List3)

        Exit = 0

        # back(Loc,Dir,"jip",RData)

        # Exits = dict(sorted(Exits.items(), key=lambda item: item[1])), print(Exits)

        if not See:

            # print("do "+str(len(listoflists)))
            good.append(
                [
                    len(listoflists),
                    "Parts["
                    + str(Testpart)
                    + "] = "
                    + str(Parts["one"])
                    + " #"
                    + str(len(listoflists)),
                ]
            )

            listoflists = []

        elif See:

            print(len(listoflists))

print("done!")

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
print(Graph)

good.sort()

for E in good:  # prnter for generating shapes
    print(E[1])

# for FoundItem in listoflists:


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
    Scores = dict()
    for x in Parts.keys():

        if "reverse" not in x:
            Scores[x] = 0

    for new in listoflists:

        for ar23 in new[4]:
            Address = ar23.split("-")[0]

            Scores[Address] = Scores[Address] + 1

    Scores = dict(sorted(Scores.items(), key=lambda item: item[1]))
    print(Scores)

    for ar4 in Parts:

        listoflists.insert(0, [0, 4, 0, 4, [ar4], 0])
        if TestRotations:
            listoflists.insert(0, [0, 0, 0, 4, [ar4], 1])
            listoflists.insert(0, [0, 0, 0, 4, [ar4], 2])
            listoflists.insert(0, [0, 0, 0, 4, [ar4], 3])

    T = 0

    Pen.clear()

    ### Number of sub-screens per screen
    Superscale = 1  #

    if ShowParts:
        Superscale = math.ceil(math.pow(len(listoflists), 0.5))
    elif ViewCombos:
        Superscale = 5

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

                lineToDraw = []

                Entry = (Page) * PerPage + R

                if Entry < len(listoflists):
                    harg = listoflists[Entry]

                    SX = -harg[3] + 5 + (R % Superscale) * 8.5
                    SY = (
                        harg[1]
                        - 1
                        + ((Superscale - 1) - math.floor(R / Superscale)) * 8.5
                    )

                    dat = harg[4]

                    Loc = [SX, SY, 0]
                    Dir = 0

                    if len(harg) > 4:
                        Dir = harg[5]

                    for en in dat:

                        drawpart(Loc, Dir, en)

                # this just handles the line drawer
                Pen.penup()
                Pen.width(2)
                along = 0
                for entry in lineToDraw:
                    along += 1
                    if entry == "none":
                        Pen.penup()
                    else:
                        # ratio = along / len(lineToDraw)
                        ratio = 0
                        # color = colorsys.hsv_to_rgb(0.1 + (ratio * 0.8), 0.9, 0.9)
                        color = colorsys.hsv_to_rgb(0.1, 0.05, 0.9)
                        Pen.color(
                            int(color[0] * 255),
                            int(color[1] * 255),
                            int(color[2] * 255),
                        )
                        xaltname = entry[0] + ratio * 0.15
                        yaltname = entry[1] + ratio * 0.15
                        Pen.goto(
                            -ScSz + ((ScSz * 2) * (xaltname)) / Squares,
                            -ScSz + ((ScSz * 2) * (yaltname)) / Squares,
                        )
                        Pen.pendown()
                Pen.penup()
                Pen.width(0.5)

            turtle.update()

input()


#'''
### UNFINISHED
""
# Anyone Stanley 1x1
# Parts["stanley"] = [[0,0,4,1],0,[[0,0,2]],[110,110,110]] #32.1k
# Mag Anubis Junction
# Parts["anubis"] = [[-1,-3,14,5],3,[[0,0,1],[-1,0,4],[-1,-1,7],[-1,-2,10],[-1,-3,13]],[45,150,150]] #2.2k
# badlands but reversed (small 2x1)
# Parts["u1"] = [[-1, 0, 6, 1], 3, [[0, 0, 1], [-1, 0, 1]], [210, 210, 10]] #141901
# Rusty small L
# Parts["u2"] = [[1, 1, 14, 2], 0, [[0, 0, 1], [1, 0, 7], [1, 1, 13]], [210, 110, 10]] #5558
# Anyone 3x1 straight
# Parts["u3"] = [[0, 2, 12, 2], 0, [[0, 0, 1], [0, 1, 6], [0, 2, 11]], [110, 110, 10]]
# Doge Module #15 (badlands)
# Parts["u4"] = [[0,1,6,2],1,[[0,0,1],[0,1,5]],[155-30,55,155]] #12.4k
# Ballistic Michigan #11 3x1 straight
# Parts["u5"] = [[0,2,10,3],0,[[0,0,1],[0,1,5],[0,2,9]],[255,50,10]] #8.1k
# BlackIce Terminal (4x long alpine)
# Parts["u7"] = [[0,3,14,4],3,[[0,0,1],[0,1,5],[0,2,9],[0,3,13]],[13, 209, 122]] #4.2k
# papyrus module (wonky shape)
# Parts["u8"] = [[1, 2, 14,4], 3, [[0, 0, 1], [1, 0, 1], [1, 1, 1], [1, 2, 1]], [123, 43, 64]] #2383
# Mausmix Unknown (eotl)
# Parts["u9"] = [[-1,2,17,4],3,[[0,0,1],[0,1,6],[0,2,11],[-1,2,16]],[100,200,150]] #8.1k
# gm_warehouse module 3x1
# Parts["u10"] = [[0,2,15,3],0,[[0,0,1],[0,1,6],[0,2,11]],[49, 50, 53]] #7.8k

# Joe Costco (2x2 with exit in line)
# Parts["u12"] = [[0,1,10,2],0,[[0,0,1],[-1,1,9],[-1,0,1],[0,1,9]],[16, 79, 91]] #345
# Qwerty Coal Plant (blob)
# Parts["u13"] = [[-2, 0, 14, 2], 0, [[0, 0, 1], [-1, 0, 7], [0, 1, 1], [-2, 0, 13], [-1, 1, 7]], [51, 13, 73]] #6619
# EvolWeapon Countryside (reverse badlands)
# Parts["u14"] = [[-1, 0, 10,2], 3, [[0, 0, 1], [-1, 0, 1]], [161, 178, 93]] #6765
# Andy Odd L (eotl but lengths are swapped)
# Parts["u15"] = [[-2, 1, 23,4], 3, [[0, 0, 1], [0, 1, 8], [-1, 1, 15], [-2, 1, 22]], [72,124,91]] #66285
# Canyon Fork
# Parts["u16"] = [[-2, -2, 34, 4], 0, [[0, 0, 1], [-1, 0, 9], [-1, -1, 17], [-1, -2, 25], [-2, -2, 33]], [110, 210, 210]]
# FresnoSnubber Potomac Trough (eotl)
# Parts["u17"] = [[-1, 2, 18, 3], 3, [[0, 0, 1], [0, 1, 7], [0, 2, 13], [-1, 2, 17]], [120,200,60]] #89455
# Fuel Dixon (strange snake)
# Parts["u18"] = [[-3, -1, 26, 4], 3, [[0, 0, 1], [-1, 0, 7], [-2, 0, 13], [-3, 0, 19], [-3, -1, 25]], [110, 110, 110]] #82997


"""
### Phased Out
#Albert Industrial #0
Parts["fat"] = [[1,3,9,5],0,[[0,0,1],[1,0,1],[1,1,2],[0,1,3],[0,2,6],[0,3,6],[1,2,7],[1,3,8]],[0,191,255]]
#Mesa Siding #1
Parts["mms"] = [[-2,0,30,7],2,[[0,0,1],[0,1,7],[-1,1,11],[-2,1,11],[-3,1,17],[-2,0,29],[-3,0,23]],[100,20,20]]
#Laz New Jersey #2
Parts["mma"] = [[0,2,8,3],0,[[0,0,1],[0,1,4],[1,1,4],[0,2,7],[1,2,4]],[255,93,0]]
#Joe Branchwood
#Parts["blc"] = [[0,2,10,3],3,[[0,0,1],[0,1,5],[0,2,9],[0,3,9]],[160, 22, 233]] #5.7k
#Seabo Tropicana #4
Parts["sea"] = [[0,2,7,3],0,[[0,0,1],[0,1,4],[0,2,6],[1,2,6]],[255,191,0]]
#Laz Gorge #6
Parts["wva"] = [[-2,2,14,5],2,[[0,0,1],[0,1,4],[0,2,7],[-1,2,10],[-2,2,13]],[30,100,100]]
#Laz Snow #9
Parts["wsc"] = [[3,0,11,4],0,[[0,0,1],[1,0,4],[2,0,7],[3,0,10]],[151,242,51]]
#"Industrial City Zone"
Parts["downtown"] = combiner([[[-2,0,9,3],3,[[0,0,1],[-1,0,4],[-2,0,8]],[140,73,72]],[[1,1,10,3],2,[[0,0,1],[0,1,5],[1,1,9],[-1,0,1],[-1,1,1]],[100,80,40]]]) #4.7k
#Joeconqueror Downtown #11
#Parts["jip"] = [[-2,0,9,3],3,[[0,0,1],[-1,0,4],[-2,0,8]],[140,73,72]]

#Anyone 991 Infra #10
#Parts["rri"] = [[-1,1,10,3],3,[[0,0,1],[-1,0,10],[0,1,5],[-1,1,9]],[120,180,22]]
#"""

#'''
""
### ISSUED - NOT TAKEN
# Potential #9 2x2 horeshoe curve
# Parts["i1"] = [[1,0,26,4],2,[[0,0,1],[1,0,9],[0,1,17],[1,1,25]],[156, 153, 214]] #416
# Parts["i2"] = [[-1, 1, 10], 0, [[0, 0, 1], [0, 1, 1], [-1, 1, 1]], [45, 45, 45]] #73854
# Parts["i3"] = [[1, 1, 10], 0, [[0, 0, 1], [0, 1, 1], [1, 1, 1]], [210, 110, 210]] #75933
# Parts["i4"] = [[-2, 1, 14, 3], 3, [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, 1, 1]], [110, 210, 10]] #298544
# mirrored anubis junction
# Parts["i6"] = [[1, -3, 17, 4], 1, [[0, 0, 1], [1, 0, 1], [1, -1, 1], [1, -2, 1], [1, -3, 1]], [40, 10, 10]] #89455
