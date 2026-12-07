import argparse


class Node():
    def __init__(self, state, parent, action):
        self.state = state
        self.parent = parent
        self.action = action


class NodePriority(Node):
    """Noeud enrichi du coût parcouru (cost) et de l'évaluation f = cost + h (value) pour A*."""

    def __init__(self, state, parent, action, cost, value):
        super().__init__(state, parent, action)
        self.cost = cost
        self.value = value


class StackFrontier():
    """Frontière gérée comme une pile (LIFO) pour le parcours en profondeur."""

    def __init__(self):
        self.frontier = []

    def add(self, node):
        self.frontier.append(node)

    def contains_state(self, state):
        return any(node.state == state for node in self.frontier)

    def empty(self):
        return len(self.frontier) == 0

    def remove(self):
        if self.empty():
            raise Exception("empty frontier")
        else:
            node = self.frontier[-1]
            self.frontier = self.frontier[:-1]
            return node


class QueueFrontier(StackFrontier):
    """Frontière gérée comme une file (FIFO) pour le parcours en largeur."""

    def remove(self):
        if self.empty():
            raise Exception("empty frontier")
        else:
            # On retire le premier noeud ajouté (le plus ancien) au lieu du dernier
            node = self.frontier[0]
            self.frontier = self.frontier[1:]
            return node


class PriorityQueueFrontier(StackFrontier):
    """Frontière à priorité pour A* : retire le noeud ayant la plus petite valeur (coût + heuristique)."""

    def remove(self):
        if self.empty():
            raise Exception("empty frontier")
        else:
            meilleur_index = 0
            for i in range(1, len(self.frontier)):
                if self.frontier[i].value < self.frontier[meilleur_index].value:
                    meilleur_index = i
            return self.frontier.pop(meilleur_index)


class Maze():

    def __init__(self, filename):

        # Read file and set height and width of maze
        with open(filename) as f:
            contents = f.read()

        # Validate start and goal
        if contents.count("A") != 1:
            raise Exception("maze must have exactly one start point")
        if contents.count("B") != 1:
            raise Exception("maze must have exactly one goal")

        # Determine height and width of maze
        contents = contents.splitlines()
        self.height = len(contents)
        self.width = max(len(line) for line in contents)

        # Keep track of walls
        self.walls = []
        for i in range(self.height):
            row = []
            for j in range(self.width):
                try:
                    if contents[i][j] == "A":
                        self.start = (i, j)
                        row.append(False)
                    elif contents[i][j] == "B":
                        self.goal = (i, j)
                        row.append(False)
                    elif contents[i][j] == " ":
                        row.append(False)
                    else:
                        row.append(True)
                except IndexError:
                    row.append(False)
            self.walls.append(row)

        self.solution = None


    def print(self):
        solution = self.solution[1] if self.solution is not None else None
        print()
        for i, row in enumerate(self.walls):
            for j, col in enumerate(row):
                if col:
                    print("██", end="")
                elif (i, j) == self.start:
                    print(" A", end="")
                elif (i, j) == self.goal:
                    print(" B", end="")
                elif solution is not None and (i, j) in solution:
                    print(" *", end="")
                else:
                    print("  ", end="")
            print()
        print()


    def neighbors(self, state):
        row, col = state
        candidates = [
            ("up", (row - 1, col)),
            ("down", (row + 1, col)),
            ("left", (row, col - 1)),
            ("right", (row, col + 1))
        ]

        result = []
        for action, (r, c) in candidates:
            if 0 <= r < self.height and 0 <= c < self.width and not self.walls[r][c]:
                result.append((action, (r, c)))
        return result


    def h(self, node):
        """Heuristique de Manhattan : distance |x_B - x_N| + |y_B - y_N| vers l'arrivée."""
        ligne_noeud, col_noeud = node.state
        ligne_but, col_but = self.goal
        return abs(ligne_but - ligne_noeud) + abs(col_but - col_noeud)


    def solve(self, type_frontier=StackFrontier):
        """Finds a solution to maze, if one exists."""

        # Keep track of number of states explored
        self.num_explored = 0

        # Création du noeud de départ (avec coût 0 et heuristique si recherche A*)
        if type_frontier == PriorityQueueFrontier:
            start = NodePriority(state=self.start, parent=None, action=None, cost=0, value=0)
            start.value = self.h(start)
        else:
            start = Node(state=self.start, parent=None, action=None)

        # Initialize frontier to just the starting position
        frontier = type_frontier()
        frontier.add(start)

        # Initialize an empty explored set
        self.explored = set()

        # Keep looping until solution found
        while True:

            # If nothing left in frontier, then no path
            if frontier.empty():
                raise Exception("no solution")

            # Choose a node from the frontier
            node = frontier.remove()
            self.num_explored += 1

            # If node is the goal, then we have a solution
            if node.state == self.goal:
                actions = []
                cells = []
                while node.parent is not None:
                    actions.append(node.action)
                    cells.append(node.state)
                    node = node.parent
                actions.reverse()
                cells.reverse()
                self.solution = (actions, cells)
                return

            # Mark node as explored
            self.explored.add(node.state)

            # Add neighbors to frontier
            for action, state in self.neighbors(node.state):
                if not frontier.contains_state(state) and state not in self.explored:
                    if type_frontier == PriorityQueueFrontier:
                        cout_enfant = node.cost + 1
                        child = NodePriority(state=state, parent=node, action=action, cost=cout_enfant, value=0)
                        child.value = cout_enfant + self.h(child)
                    else:
                        child = Node(state=state, parent=node, action=action)
                    frontier.add(child)


    def output_image(self, filename, show_solution=True, show_explored=False):
        from PIL import Image, ImageDraw
        cell_size = 50
        cell_border = 2

        # Create a blank canvas
        img = Image.new(
            "RGBA",
            (self.width * cell_size, self.height * cell_size),
            "black"
        )
        draw = ImageDraw.Draw(img)

        solution = self.solution[1] if self.solution is not None else None
        for i, row in enumerate(self.walls):
            for j, col in enumerate(row):

                # Walls
                if col:
                    fill = (40, 40, 40)

                # Start
                elif (i, j) == self.start:
                    fill = (255, 0, 0)

                # Goal
                elif (i, j) == self.goal:
                    fill = (0, 171, 28)

                # Solution
                elif solution is not None and show_solution and (i, j) in solution:
                    fill = (220, 235, 113)

                # Explored
                elif solution is not None and show_explored and (i, j) in self.explored:
                    fill = (212, 97, 85)

                # Empty cell
                else:
                    fill = (237, 240, 252)

                # Draw cell
                draw.rectangle(
                    ([(j * cell_size + cell_border, i * cell_size + cell_border),
                      ((j + 1) * cell_size - cell_border, (i + 1) * cell_size - cell_border)]),
                    fill=fill
                )

        img.save(filename)


if __name__ == "__main__":
    # Configuration des options de la ligne de commande
    parser = argparse.ArgumentParser(description="Search a solution in a maze.")
    parser.add_argument(
        "fichier",
        metavar="maze.txt",
        help="text file with a description of a maze"
    )

    # Options mutuellement exclusives pour le choix de l'algorithme
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-d", "--depth-first", action="store_true", help="depth first search")
    group.add_argument("-b", "--breadth-first", action="store_true", help="breadth first search")
    group.add_argument("-a", "--a-star", action="store_true", help="A* search")

    args = parser.parse_args()

    # Choix de la frontière (par défaut : parcours en profondeur)
    type_frontiere = StackFrontier
    if args.breadth_first:
        type_frontiere = QueueFrontier
    elif args.a_star:
        type_frontiere = PriorityQueueFrontier

    m = Maze(args.fichier)
    print("Maze:")
    m.print()
    print("Solving...")
    m.solve(type_frontiere)
    print("States Explored:", m.num_explored)
    print("Solution:")
    m.print()
    m.output_image("maze.png", show_explored=True)
