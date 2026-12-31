import random
import copy
import time
import turtle  # Initializing Turtle
import tracemalloc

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

zone = 380


Height = 112  # 118


Pen.goto(-zone, -zone)
Pen.pendown()
Pen.goto(zone, -zone)
Pen.goto(zone, zone)
Pen.goto(-zone, zone)
Pen.goto(-zone, -zone)
Pen.penup()

# coloratchet
crt_mov = 1


def crt():

    global crt_mov
    x = crt_mov % 3
    y = math.floor(crt_mov / 3) % 3
    z = math.floor(crt_mov / 9) % 3

    crt_mov = crt_mov + 1

    return [10 + x * 100, 10 + y * 100, 10 + z * 100]


def fill(x, y, rgb, z):

    Inset = (z / (50 * (Length / 8))) + 1

    Pen.penup()
    Pen.fillcolor(rgb[0], rgb[1], rgb[2])
    Pen.color(rgb[0], rgb[1], rgb[2])
    Pen.begin_fill()
    Pen.goto(
        -zone + ((zone * 2) * (x)) / Squares + Inset,
        -zone + ((zone * 2) * (y)) / Squares + Inset,
    )
    Pen.pendown()
    Pen.goto(
        -zone + ((zone * 2) * (x)) / Squares + Inset,
        -zone + ((zone * 2) * (y + 1)) / Squares - Inset,
    )
    Pen.goto(
        -zone + ((zone * 2) * (x + 1)) / Squares - Inset,
        -zone + ((zone * 2) * (y + 1)) / Squares - Inset,
    )
    Pen.goto(
        -zone + ((zone * 2) * (x + 1)) / Squares - Inset,
        -zone + ((zone * 2) * (y)) / Squares + Inset,
    )
    Pen.goto(
        -zone + ((zone * 2) * (x)) / Squares + Inset,
        -zone + ((zone * 2) * (y)) / Squares + Inset,
    )
    Pen.end_fill()
    # Pen.color(255-rgb[0],255-rgb[1],255-rgb[2])
    # Pen.write("  "+str(z), font=("Verdana",20,"bold"))

    Pen.penup()


# for x in range(8):
#    fill(random.randint(0,Squares-1),random.randint(0,Squares-1),random.randint(30,200),random.randint(30,200),random.randint(30,200))
import time
import random

Superscale = 1

Length = 8

Squares = Length * Superscale
Inset = 1

grid = []


Scale = 30
Fore = 0.45

Pen.penup()
for x in range(Squares):
    grid = grid + [[]]

    if x % Length == (Length - 1):

        Pen.goto(-zone + ((zone * 2) * (x + 1)) / Squares, -zone)
        Pen.pendown()
        Pen.goto(-zone + ((zone * 2) * (x + 1)) / Squares, zone)
        Pen.penup()

        Pen.goto(-zone, -zone + ((zone * 2) * (x + 1)) / Squares)
        Pen.pendown()
        Pen.goto(+zone, -zone + ((zone * 2) * (x + 1)) / Squares)
        Pen.penup()

    for y in range(Squares):
        grid[x].append([-Height])


gridcopy = copy.deepcopy(grid)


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


def arrow(L, D, C):

    x = L[0]
    y = L[1]

    Pen.color(C[0], C[1], C[2])

    Pen.penup()

    # Pen.fillcolor(C[0],C[1],C[2])
    Pen.fillcolor(0, 0, 0)
    ext = remapper(D, [0, -0.5])
    BaseX = -zone + ((zone * 2) * (x + 0.5 + ext[0])) / Squares
    BaseY = -zone + ((zone * 2) * (y + 0.5 + ext[1])) / Squares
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


def back(L, D, PID, dat):

    global Loc
    global Dir
    global Draw

    Part = Parts[PID]

    Dir = (D - Part[1]) % 4
    final = remapper(Dir, Part[0])

    Loc = [L[0] - final[0], L[1] - final[1], Loc[2] - Part[0][2]]

    for en in dat:

        grid[en[0]][en[1]].pop(-1)


def placepart(L, D, PID):

    global Loc
    global Dir
    global Draw

    record = []

    Part = Parts[PID]

    tofill = []

    for block in Part[2]:

        rot = remapper(D, block)
        potx = L[0] + rot[0]
        poty = L[1] + rot[1]

        if not Draw:
            if not ((Length - 1) >= potx >= 0) or not ((Length - 1) >= poty >= 0):

                # print("wall", potx,poty)
                return []

            elif (grid[potx][poty][-1] + Height) >= L[2] + block[2]:

                # print(grid)
                # print(potx,poty,Loc)
                return []

        tofill.append([potx, poty, L[2] + block[2]])

    for en in tofill:

        if Draw:

            fill(en[0], en[1], Part[3], en[2])
        else:
            record.append([en[0], en[1]])
            grid[en[0]][en[1]].append(en[2])

    final = remapper(D, Part[0])

    Loc = [L[0] + final[0], L[1] + final[1], Loc[2] + Part[0][2]]
    Dir = (D + Part[1]) % 4

    if Draw:
        arrow([Loc[0], Loc[1]], Dir, Part[3])

    return record


Parts = []

Draw = 0

########################################


Blocks = 2
Used = dict()
Used[(0, 0)] = 1

good = []

import math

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

            if (abs(square[0]) + abs(square[1])) >= Blocks - 0:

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
                                    ],
                                    x,
                                    convert(U),
                                    crt(),
                                ]
                            )


# [random.randint(30,240),random.randint(30,240),random.randint(30,240)]

###################################

See = 1

###################################

if not See:
    generator(Used, Blocks)
    for x in Combos:
        print(x)

else:

    Combos = [1]


for Testpart in Combos:

    if not See:
        Parts = []
        Parts.append(Testpart)

    """
    ### DONE - DO NOT REISSUE
    #Albert Industrial #0
    Parts.append([[1,3,9,5],0,[[0,0,1],[1,0,1],[1,1,2],[0,1,3],[0,2,6],[0,3,6],[1,2,7],[1,3,8]],[0,191,255]])
    #Mesa Siding #1
    Parts.append([[-2,0,30,7],2,[[0,0,1],[0,1,7],[-1,1,11],[-2,1,11],[-3,1,17],[-2,0,29],[-3,0,23]],[100,20,20]])
    #Laz New Jersey #2
    Parts.append([[0,2,8,3],0,[[0,0,1],[0,1,4],[1,1,4],[0,2,7],[1,2,4]],[255,93,0]])
    #Seabo Sunset #4
    Parts.append([[0,2,7,3],0,[[0,0,1],[0,1,4],[0,2,6],[1,2,6]],[255,191,0]])
    #Laz Gorge #6
    Parts.append([[-2,2,14,5],2,[[0,0,1],[0,1,4],[0,2,7],[-1,2,10],[-2,2,13]],[30,100,100]])
    #Blue Mill Zone #7
    Parts.append([[1,1,10,3],2,[[0,0,1],[0,1,5],[1,1,9],[-1,0,1],[-1,1,1]],[100,80,40]]) #4.7k
    #Scythe Yard #8
    Parts.append([[-3,1,10,5],3,[[0,0,1],[0,1,4],[-1,1,7],[-2,1,9],[-3,1,9]],[170,170,100]])
    #Laz Snow #9
    Parts.append([[3,0,11,4],0,[[0,0,1],[1,0,4],[2,0,7],[3,0,10]],[151,242,51]])
    ''

    ### UNFINISHED - DO NOT REISSUE
    #Anyone Stanley 1x1
    Parts.append([[0,0,4,1],0,[[0,0,2]],[110,110,110]]) #32.1k
    #Mag Anubis Junction
    Parts.append([[-1,-3,14,5],3,[[0,0,1],[-1,0,4],[-1,-1,7],[-1,-2,10],[-1,-3,13]],[45,150,150]]) #2.2k
    """

    """
    Parts.append([[3, 0, 14,4], 0, [[0, 0, 1], [1, 0, 1], [2, 0, 1], [3, 0, 1]], [25,25,25]]) #12201
    Parts.append([[-2, -1, 14,4], 2, [[0, 0, 1], [-1, 0, 1], [-2, 0, 1], [-2, -1, 1]], crt()]) #12502]
    Parts.append([[2, -1, 14,4], 2, [[0, 0, 1], [1, 0, 1], [2, 0, 1], [2, -1, 1]], crt()]) #12730
    Parts.append([[-2, 1, 14,4], 2, [[0, 0, 1], [0, 1, 1], [-1, 1, 1], [-2, 1, 1]], crt()]) #12816
    Parts.append([[2, 1, 14,4], 0, [[0, 0, 1], [0, 1, 1], [1, 1, 1], [2, 1, 1]], crt()]) #12821
    Parts.append([[2, 1, 14,4], 2, [[0, 0, 1], [0, 1, 1], [1, 1, 1], [2, 1, 1]],  crt()]) #13176
    Parts.append([[-1, 2, 14,4], 0, [[0, 0, 1], [0, 1, 1], [-1, 1, 1], [-1, 2, 1]],  crt()]) #13270
    Parts.append([[0, 3, 14,4], 0, [[0, 0, 1], [0, 1, 1], [0, 2, 1], [0, 3, 1]],  crt()]) #13499
    Parts.append([[-1, 2, 14,4], 1, [[0, 0, 1], [-1, 0, 1], [-1, 1, 1], [-1, 2, 1]],  crt()]) #13519

    #"""
    ### DONE
    # Mag City17 #3
    Parts.append([[2, 0, 9, 2], 2, [[0, 0, 1], [1, 0, 22], [2, 0, 8]], [30, 30, 100]])
    # Alpine Climb #5
    # Parts.append([[0,1,6,2],3,[[0,0,1],[0,1,5]],[30,100,30]])
    # Anyone 991 Infra #10
    Parts.append(
        [
            [-1, 1, 10, 3],
            3,
            [[0, 0, 1], [-1, 0, 10], [0, 1, 5], [-1, 1, 9]],
            [120, 180, 22],
        ]
    )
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
    # Joe #2
    Parts.append(
        [[0, 2, 10, 3], 3, [[0, 0, 1], [0, 1, 5], [0, 2, 9], [0, 3, 9]], [160, 22, 233]]
    )  # 5.7k
    # Joe #3
    Parts.append(
        [
            [-4, 0, 22, 5],
            3,
            [[0, 0, 1], [-1, 0, 6], [-2, 0, 11], [-3, 0, 16], [-4, 0, 21]],
            [36, 85, 148],
        ]
    )
    # TechChris Lumbermill
    Parts.append(
        [
            [-1, 1, 15, 4],
            0,
            [[0, 0, 1], [-1, 0, 5], [0, 1, 9], [-1, 1, 14]],
            [22, 30, 171],
        ]
    )  # 7.8k
    #'''

    ### UNFINISHED
    # Qwerty 2ft #14
    # Parts.append([[2,0,9,3],1,[[0,0,1],[1,0,4],[2,0,8]],[255-140,255-73,255-72]]) #5.5k
    # Doge Module #15
    # arts.append([[0,1,6,2],1,[[0,0,1],[0,1,5]],[155-30,55,155]]) #12.4k
    # Ballistic Michigan #11
    # Parts.append([[0,2,10,3],0,[[0,0,1],[0,1,5],[0,2,9]],[255,50,10]]) #8.1k
    # Pain Unknown  #15
    # Parts.append([[-1,0,8,4],3,[[0,0,1],[-1,0,7],[0,1,3],[-1,1,5]],[220,31,212]]) #7.7k
    # BlackIce Terminal
    # Parts.append([[0,3,14,4],3,[[0,0,1],[0,1,5],[0,2,9],[0,3,13]],[13, 209, 122]]) #4.2k
    # papyrus module
    # Parts.append([[1, 2, 14,4], 3, [[0, 0, 1], [1, 0, 1], [1, 1, 1], [1, 2, 1]], [123, 43, 64]]) #2383
    # Mausmix Unknown
    # Parts.append([[-1,2,17,4],3,[[0,0,1],[0,1,6],[0,2,11],[-1,2,16]],[100,200,150]]) #8.1k
    # Goldstone Yard
    Parts.append(
        [
            [-3, 2, 17, 6],
            3,
            [[0, 0, 1], [0, 1, 4], [0, 2, 7], [-1, 2, 10], [-2, 2, 13], [-3, 2, 16]],
            [163, 56, 75],
        ]
    )  # 17233
    # Devland
    # Parts.append([[0,1,6,2],1,[[0,0,1],[0,1,5]],[200-30,100,200-30]])
    # Laz Refinery
    Parts.append(
        [
            [-2, 1, 14, 4],
            2,
            [[0, 0, 1], [0, 1, 4], [-1, 0, 7], [-1, 1, 10], [-2, 1, 13]],
            [59, 54, 209],
        ]
    )  # 2.3k
    #'''

    ### ISSUED - NOT TAKEN
    # Small Left-hand 2x1 (not alpine)
    # Parts.append([[-1, 0, 10,2], 3, [[0, 0, 1], [-1, 0, 1]], [161, 178, 93]]) #6765
    # Long alpine (left 3x1)
    # Parts.append([[0, 2, 10,3], 3, [[0, 0, 1], [0, 1, 1], [0, 2, 1]], [192, 229, 60]]) #4686
    # Potential #5
    # Parts.append([[-3,0,14,4],3,[[0,0,1],[-1,0,5],[-2,0,9],[-3,0,13]],[67, 193, 11]]) #402
    # Potential #7
    # Parts.append([[0,1,9,2],0,[[0,0,1],[0,1,1]],[81, 174, 189]]) #1113
    # Potential #8
    # Parts.append([[0,1,7,2],0,[[0,0,1],[-1,1,6],[-1,0,6],[0,1,6]],[16, 79, 91]]) #345
    # Potential #9
    # Parts.append([[1,0,20,4],2,[[0,0,1],[1,0,7],[0,1,13],[1,1,19]],[156, 153, 214]]) #416
    #'''

    Lookat = []

    for t1 in range(Length):

        for t2 in range(Length - 1):

            Lookat.append([t1, t2, 0])

    # Lookat = []
    # Lookat = [[6,5,0]]

    listoflists = []
    Centrality = 0.3
    filled = 0
    Flex = 3
    if See:
        Flex = 2
    Index = 8

    hash = dict()

    Found = 0

    Lenparts = len(Parts) - (Flex + 1)

    FixGrade = 1

    if FixGrade == 1:

        for entrant in Parts:

            maindat = entrant[0]
            maindat[2] = (maindat[3] - 1) * 5 + 2

            for bloc in entrant[2]:

                bloc[2] = 1

            # print(entrant)

    # @profile
    def recurslist(done, todo):

        global Found
        global moved
        global called
        global hash

        if Found < 1000000:

            Add = remapper(Dir, [0, 0])
            # print("add"+str(Add))
            TestLocX = Loc[0] + Add[0]
            TestLocY = Loc[1] + Add[1]

            if (0 <= TestLocX < Length) and (0 <= TestLocY < Length):
                if (grid[TestLocX][TestLocY][-1] + Height) <= (Loc[2]):
                    # print(len(done),Lenparts)
                    # global filled

                    # called = called + 1
                    if len(done) > Lenparts:
                        # print("c")
                        # if False:

                        Truu = True  # (Index in done) and ((done.index(Index) < len(Parts)*(1-Centrality)) & (done.index(Index) > len(Parts)*Centrality))
                        # Truu = True

                        if Truu:

                            S = ""
                            for en in done:
                                S = S + str(en)

                            # print(S)
                            hash[S] = [StockX, StockY, done]

                            if See:
                                Found = (
                                    Found + 1
                                )  ##########################################################

                    for L in todo:

                        data = placepart(Loc, Dir, L)

                        # print("does "+str(L)+" work?" + str(data))
                        if len(data) != 0:

                            D1 = done[:]
                            D1.append(L)
                            D2 = todo[:]
                            D2.remove(L)

                            recurslist(D1, D2)
                            # print("end - loopback")

                            back(Loc, Dir, L, data)

            # else:

            # print("output was blocked")

    import math

    import time

    # if __name__ == '__main__':

    timeone = time.time()

    overall = 0
    for wow in Lookat:

        t1 = time.time()
        if See:
            print("Checking " + str(wow))
        Loc = wow[:]
        Dir = 0
        moved = 1
        called = 1

        more = len(hash)

        StockX = Loc[0]
        StockY = Loc[1]

        grid = copy.deepcopy(gridcopy)
        grid[StockX][StockY].append(-2)

        recurslist([], list(range(len(Parts))))

        overall = overall + moved
        t2 = time.time()

        eff = round(((t2 - t1) * 30000000) / moved)
        eff2 = round(((t2 - t1) * 30000000) / called)

        # print("Explored " + str(moved)+", 10^"+str(round(math.log10(overall),2))+" seen so far, "+str(len(hash)-more)+" more solutions, "+str(eff)+" ticks per move, "+str(eff2)+" ticks per call")

    if not See:  # and len(hash) >= (1200)):

        # print("Parts.append("+str(Testpart)+") #"+str(len(hash)))
        print("do " + str(len(hash)))
        good.append(
            [len(hash), "Parts.append(" + str(Testpart) + ") #" + str(len(hash))]
        )

        hash = dict()

    elif See:

        print(len(hash))


print("done!")

good.sort()

for E in good:
    print(E[1])

if len(Combos) <= 1:

    """recursive arrangement checker pseudocode

    have the current board state + a list of possible choices for this branch
    for every option in the list:
        if block can be placed there, place it, update the board, and explore deeper
        if it cannot be placed and the depth is below 5, snapshot the entry.

    after completing every option, return up 1 level, erase this piece, and continue




    """

    for ent in hash:

        listoflists.append(hash[ent])

    #
    Scores = dict()
    for x in list(Parts.keys()):

        Scores[x] = [0, x]

    for new in listoflists:

        for ar23 in new[2]:

            Scores[ar23][0] = Scores[ar23][0] + 1

    Scores.sort()
    print(Scores)

    for ar4 in Scores:

        listoflists.insert(0, [2, 2, [ar4[1]]])

    Draw = 1
    T = 0

    Pen.clear()

    Superscale = 1  # math.ceil(math.pow(len(listoflists),0.5))

    Squares = Length * Superscale
    Inset = 1

    grid = []

    Scale = 55 / (math.pow(Squares / Length, 0.5))
    Fore = 0.45

    Pen.penup()
    for x in range(Squares):
        grid = grid + [[]]

        if x % Length == (Length - 1):

            Pen.goto(-zone + ((zone * 2) * (x + 1)) / Squares, -zone)
            Pen.pendown()
            Pen.goto(-zone + ((zone * 2) * (x + 1)) / Squares, zone)
            Pen.penup()

            Pen.goto(-zone, -zone + ((zone * 2) * (x + 1)) / Squares)
            Pen.pendown()
            Pen.goto(+zone, -zone + ((zone * 2) * (x + 1)) / Squares)
            Pen.penup()

        for y in range(Squares):
            grid[x].append(-1)

    for harg in listoflists:

        SX = harg[0]
        SY = harg[1]

        Loc = [
            SX + ((T % Superscale) * Length),
            SY + (math.floor(T / Superscale) * Length),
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

                    SX = harg[0] + (R % Superscale) * 8.5
                    SY = harg[1] + ((Superscale - 1) - math.floor(R / Superscale)) * 8.5
                    dat = harg[2]

                    Loc = [SX + ((0) * Length), SY + (math.floor(0) * Length), 0]
                    Dir = 0

                    for en in dat:

                        placepart(Loc, Dir, en)

            turtle.update()

input()
