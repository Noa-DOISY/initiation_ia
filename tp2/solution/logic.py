import itertools, functools


class Sentence():
    def evaluate(self, model):
        """Evaluates the logical sentence."""
        raise Exception("nothing to evaluate")

    def formula(self):
        """Returns string formula representing logical sentence."""
        return ""

    def symbols(self):
        """Returns a set of all symbols in the logical sentence."""
        return set()

    @classmethod
    def validate(cls, sentence):
        if not isinstance(sentence, Sentence):
            raise TypeError("must be a logical sentence")

    @classmethod
    def parenthesize(cls, s):
        """Parenthesizes an expression if not already parenthesized."""
        def balanced(s):
            """Checks if a string has balanced parentheses."""
            count = 0
            for c in s:
                if c == "(":
                    count += 1
                elif c == ")":
                    if count <= 0:
                        return False
                    count -= 1
            return count == 0
        if not len(s) or s.isalpha() or (
            s[0] == "(" and s[-1] == ")" and balanced(s[1:-1])
        ):
            return s
        else:
            return f"({s})"


class Empty(Sentence):

    def __init__(self):
        pass

    def __eq__(self, other):
        return isinstance(other, Empty)

    def __hash__(self):
        return hash(("empty"))

    def __repr__(self):
        return "empty clause"

    def evaluate(self, model):
        return False

    def formula(self):
        return "False"

    

class Symbol(Sentence):
    def __init__(self, name):
        self.name = name

    def __eq__(self, other):
        return isinstance(other, Symbol) and self.name == other.name

    def __lt__(self, other):
        if isinstance(other, Symbol):
            return self.name < other.name
        else:
            return True

    def __hash__(self):
        return hash(("symbol", self.name))

    def __repr__(self):
        return self.name

    def evaluate(self, model):
        try:
            return bool(model[self.name])
        except KeyError:
            raise EvaluationException(f"variable {self.name} not in model")

    def formula(self):
        return self.name

    def symbols(self):
        return {self.name}


class Not(Sentence):
    def __init__(self, operand):
        Sentence.validate(operand)
        self.operand = operand

    def __eq__(self, other):
        return isinstance(other, Not) and self.operand == other.operand

    def __lt__(self, other):
        if isinstance(other, Symbol):
            return False
        elif isinstance(other, Not):
            return self.operand < other.operand
        else:
            return True

    def __hash__(self):
        return hash(("not", hash(self.operand)))

    def __repr__(self):
        return f"Not({self.operand})"

    def evaluate(self, model):
        return not self.operand.evaluate(model)

    def formula(self):
        return "¬" + Sentence.parenthesize(self.operand.formula())

    def symbols(self):
        return self.operand.symbols()


class And(Sentence):
    def __init__(self, *conjuncts):
        for conjunct in conjuncts:
            Sentence.validate(conjunct)
        self.conjuncts = list(conjuncts)

    def __eq__(self, other):
        return isinstance(other, And) and self.conjuncts == other.conjuncts

    def __hash__(self):
        return hash(
            ("and", tuple(hash(conjunct) for conjunct in self.conjuncts))
        )

    def __repr__(self):
        conjunctions = ", ".join(
            [str(conjunct) for conjunct in self.conjuncts]
        )
        return f"And({conjunctions})"

    def add(self, conjunct):
        Sentence.validate(conjunct)
        self.conjuncts.append(conjunct)

    def evaluate(self, model):
        return all(conjunct.evaluate(model) for conjunct in self.conjuncts)

    def formula(self):
        if len(self.conjuncts) == 1:
            return self.conjuncts[0].formula()
        return " ∧ ".join([Sentence.parenthesize(conjunct.formula())
                           for conjunct in self.conjuncts])

    def symbols(self):
        return set.union(*[conjunct.symbols() for conjunct in self.conjuncts])


class Or(Sentence):
    def __init__(self, *disjuncts):
        for disjunct in disjuncts:
            Sentence.validate(disjunct)
        self.disjuncts = list(disjuncts)

    def __eq__(self, other):
        return isinstance(other, Or) and self.disjuncts == other.disjuncts

    def __hash__(self):
        return hash(
            ("or", tuple(hash(disjunct) for disjunct in self.disjuncts))
        )

    def __repr__(self):
        disjuncts = ", ".join([str(disjunct) for disjunct in self.disjuncts])
        return f"Or({disjuncts})"

    def evaluate(self, model):
        return any(disjunct.evaluate(model) for disjunct in self.disjuncts)

    def formula(self):
        if len(self.disjuncts) == 1:
            return self.disjuncts[0].formula()
        return " ∨  ".join([Sentence.parenthesize(disjunct.formula())
                            for disjunct in self.disjuncts])

    def symbols(self):
        return set.union(*[disjunct.symbols() for disjunct in self.disjuncts])


class Implication(Sentence):
    def __init__(self, antecedent, consequent):
        Sentence.validate(antecedent)
        Sentence.validate(consequent)
        self.antecedent = antecedent
        self.consequent = consequent

    def __eq__(self, other):
        return (isinstance(other, Implication)
                and self.antecedent == other.antecedent
                and self.consequent == other.consequent)

    def __hash__(self):
        return hash(("implies", hash(self.antecedent), hash(self.consequent)))

    def __repr__(self):
        return f"Implication({self.antecedent}, {self.consequent})"

    def evaluate(self, model):
        return ((not self.antecedent.evaluate(model))
                or self.consequent.evaluate(model))

    def formula(self):
        antecedent = Sentence.parenthesize(self.antecedent.formula())
        consequent = Sentence.parenthesize(self.consequent.formula())
        return f"{antecedent} => {consequent}"

    def symbols(self):
        return set.union(self.antecedent.symbols(), self.consequent.symbols())


class Biconditional(Sentence):
    def __init__(self, left, right):
        Sentence.validate(left)
        Sentence.validate(right)
        self.left = left
        self.right = right

    def __eq__(self, other):
        return (isinstance(other, Biconditional)
                and self.left == other.left
                and self.right == other.right)

    def __hash__(self):
        return hash(("biconditional", hash(self.left), hash(self.right)))

    def __repr__(self):
        return f"Biconditional({self.left}, {self.right})"

    def evaluate(self, model):
        return ((self.left.evaluate(model)
                 and self.right.evaluate(model))
                or (not self.left.evaluate(model)
                    and not self.right.evaluate(model)))

    def formula(self):
        left = Sentence.parenthesize(str(self.left.formula()))
        right = Sentence.parenthesize(str(self.right.formula()))
        return f"{left} <=> {right}"

    def symbols(self):
        return set.union(self.left.symbols(), self.right.symbols())


def rm_biconditionals(proposition):
    """Replace biconditionals with implications"""
    if isinstance(proposition, Biconditional):  # Si c'est une équivalence A <=> B
        gauche = rm_biconditionals(proposition.left)
        droite = rm_biconditionals(proposition.right)
        return And(Implication(gauche, droite), Implication(droite, gauche))

    elif isinstance(proposition, Not):  # Si c'est une négation
        return Not(rm_biconditionals(proposition.operand))

    elif isinstance(proposition, And):  # Si c'est un ET
        propositions = []
        for p in proposition.conjuncts:
            propositions.append(rm_biconditionals(p))
        return And(*propositions)

    elif isinstance(proposition, Or):  # Si c'est un OU
        propositions = []
        for p in proposition.disjuncts:
            propositions.append(rm_biconditionals(p))
        return Or(*propositions)

    elif isinstance(proposition, Implication):  # Si c'est une implication
        gauche = rm_biconditionals(proposition.antecedent)
        droite = rm_biconditionals(proposition.consequent)
        return Implication(gauche, droite)

    else:
        return proposition  # Symbole ou clause vide


def rm_implications(proposition):
    """Replace implications A=>B with the rule ¬A∨B"""
    if isinstance(proposition, Implication):  # A => B devient ¬A ∨ B
        gauche = rm_implications(proposition.antecedent)
        droite = rm_implications(proposition.consequent)
        return Or(Not(gauche), droite)

    elif isinstance(proposition, Not):
        return Not(rm_implications(proposition.operand))

    elif isinstance(proposition, And):
        contenus = []
        for p in proposition.conjuncts:
            contenus.append(rm_implications(p))
        return And(*contenus)

    elif isinstance(proposition, Or):
        contenus = []
        for p in proposition.disjuncts:
            contenus.append(rm_implications(p))
        return Or(*contenus)

    else:
        return proposition


def mv_not(proposition):
    """move negations inside with de Morgan rules and remove double negations"""
    if isinstance(proposition, Not):
        operande = proposition.operand

        # Élimination de la double négation : ¬(¬A) devient A
        if isinstance(operande, Not):
            return mv_not(operande.operand)

        # Première loi de De Morgan : ¬(A ∧ B) devient (¬A ∨ ¬B)
        elif isinstance(operande, And):
            propositions = []
            for p in operande.conjuncts:
                propositions.append(mv_not(Not(p)))
            return Or(*propositions)

        # Seconde loi de De Morgan : ¬(A ∨ B) devient (¬A ∧ ¬B)
        elif isinstance(operande, Or):
            propositions = []
            for p in operande.disjuncts:
                propositions.append(mv_not(Not(p)))
            return And(*propositions)

        else:
            return proposition

    elif isinstance(proposition, And):
        propositions = []
        for p in proposition.conjuncts:
            propositions.append(mv_not(p))
        return And(*propositions)

    elif isinstance(proposition, Or):
        propositions = []
        for p in proposition.disjuncts:
            propositions.append(mv_not(p))
        return Or(*propositions)

    elif isinstance(proposition, Implication):
        return Implication(mv_not(proposition.antecedent), mv_not(proposition.consequent))

    elif isinstance(proposition, Biconditional):
        return Biconditional(mv_not(proposition.left), mv_not(proposition.right))

    else:
        return proposition


def get_sort_key(element):
    """Custom sort key to group symbols and their negations together.
    Symbols come before their negations, and pairs are sorted alphabetically.
    """
    if isinstance(element, Empty):
        return (0, "")  # False has the lowest priority
    elif isinstance(element, Symbol):
        return (1, element.name, 0)  # Symbols come first in their group
    elif isinstance(element, Not) and isinstance(element.operand, Symbol):
        return (1, element.operand.name, 1)  # Not(Symbol) comes after its symbol
    else:
        return (2, str(element))  # Other operators come last
        
def flatten(proposition):
    """Flatten proposition, e.g. A∨(B∨C) becomes A∨B∨C, and order the elements."""

    def flatten_And(proposition):
        flattened = functools.reduce(lambda l,e: l+flatten_And(e) if isinstance(e,And) else l+[flatten(e)], proposition.conjuncts, [])    
        # flattened = []
        # for conjunct in proposition.conjuncts:
        #     if isinstance(conjunct, And):
        #         flattened.extend(flatten_And(conjunct))
        #     else:
        #         flattened.append(flatten(conjunct))
        # Remove duplicates, then sort
        unique_flattened = [item for item in dict.fromkeys(flattened)]
        if (Empty() in unique_flattened):
            return [Empty()]  # If any conjunct is False/Empty, the whole And is False
        else:
            return sorted(unique_flattened, key=get_sort_key)

    def flatten_Or(proposition):
        flattened = functools.reduce(lambda l,e: l+flatten_Or(e) if isinstance(e,Or) else l+[flatten(e)], proposition.disjuncts, [])
        # flattened = []
        # for disjunct in proposition.disjuncts:
        #     if isinstance(disjunct, Or):
        #         flattened.extend(flatten_Or(disjunct))
        #     else:
        #         flattened.append(flatten(disjunct))
        # Remove duplicates and False/Empty, then sort
        unique_flattened = [item for item in dict.fromkeys(flattened) if not isinstance(item, Empty)]
        return sorted(unique_flattened, key=get_sort_key)

    if isinstance(proposition, Not):
        return proposition
    elif isinstance(proposition, And):
        flattened_and = flatten_And(proposition)
        if not flattened_and:
            return Empty()  # If all conjuncts are False/Empty, return False
        elif len(flattened_and) == 1:
            return flattened_and[0]
        else:
            return And(*flattened_and)
    elif isinstance(proposition, Or):
        flattened_or = flatten_Or(proposition)
        if not flattened_or:
            return Empty()  # If all disjuncts are False/Empty, return False
        elif len(flattened_or) == 1:
            return flattened_or[0]
        else:
            return Or(*flattened_or)
    else:
        return proposition


def apply_distribution(proposition):
    """apply distribution laws, e.g. A∨(B∧C) becomes (A∨B)∧(A∨C) """
    if isinstance(proposition, Or):
        disj = proposition.disjuncts
        (ands, others) = functools.reduce(lambda l,e:
                                          (l[0]+[e.conjuncts],l[1]) if isinstance(e,And)
                                          else (l[0],l[1]+e.disjuncts if isinstance(e,Or)
                                                else l[1]+[e]
                                                ), 
                                                disj, ([],[]))
        if ands:
            conj = functools.reduce(lambda l,and_conjuncts: 
                                        functools.reduce(lambda sl, el: 
                                            sl+list(map(lambda conjunct: el+[conjunct], and_conjuncts)),
                                            l, []),
                                        ands, [others])
            return apply_distribution(And(*list(map(lambda e: Or(*e), conj))))
        elif all(isinstance(e, Symbol) or isinstance(e, Not) or isinstance(e,Empty) for e in others):
            return Or(*others)
        else:
            return apply_distribution(Or(*others))
    elif isinstance(proposition, And):
        conj = list(map(lambda e: apply_distribution(e),proposition.conjuncts))
        return And(*conj)
    else:
        # not or litterals
        return proposition
    

def convert_to_CNF(proposition):
    """Convert proposition into Conjonctive Normal Form"""
    proposition = rm_biconditionals(proposition)  # 1. Remplacer les équivalences (<=>)
    proposition = rm_implications(proposition)    # 2. Remplacer les implications (=>)
    proposition = mv_not(proposition)             # 3. Faire descendre les négations (De Morgan)
    proposition = flatten(proposition)            # 4. Aplatir et trier avant distribution
    proposition = apply_distribution(proposition) # 5. Distribuer les OU sur les ET
    proposition = flatten(proposition)            # 6. Aplatir et trier les clauses finales
    return proposition


def resolve(c1, c2):
    """Apply resolution inference to two clauses, assuming they are sorted with get_sort_key."""
    """e.g. A∨B∨¬D and ¬B∨C becomes [A∨C∨¬D] """
    # Extract literals from clauses (c1 and c2 are Or objects or single literals)
    literals1 = c1.disjuncts if isinstance(c1, Or) else [c1]
    literals2 = c2.disjuncts if isinstance(c2, Or) else [c2]

    resolvents = set()  # Use a set to avoid duplicates

    # Iterate over all pairs of literals in c1 and c2 to never miss complementary literals
    for lit1 in literals1:
        for lit2 in literals2:
            # Check if lit1 and lit2 are complementary
            if (isinstance(lit1, Not) and lit1.operand == lit2) or (isinstance(lit2, Not) and lit2.operand == lit1):
                # Remove lit1 and lit2, combine the rest
                new_literals = [l for l in literals1 if l != lit1] + [l for l in literals2 if l != lit2]
                if not new_literals:
                    resolvents.add(Empty())  # Empty clause (False)
                elif len(new_literals) == 1:
                    resolvents.add(new_literals[0])
                else:
                    # Deduplicate, filter Empty() and sort the new literals
                    unique_literals = [item for item in dict.fromkeys(new_literals) if not isinstance(item, Empty)]
                    if not unique_literals:
                        resolvents.add(Empty())
                    elif len(unique_literals) == 1:
                        resolvents.add(unique_literals[0])
                    else:
                        resolvents.add(Or(*sorted(unique_literals, key=get_sort_key)))

    # Convert resolvents to a list and return
    return list(resolvents)


def is_tautology(clause):
    """Check if a clause is a tautology (contains both X and ¬X)."""
    if not isinstance(clause, Or):
        return False
    litteraux = set(clause.disjuncts)
    for lit in litteraux:
        if isinstance(lit, Not) and lit.operand in litteraux:
            return True
    return False


def resolution_inference(knowledge, query):
    """Apply inference rules and resolution to prove knowledge base entails query."""
    """Return True if knowledge base entails query; False otherwise"""
    """NB: Use the naive algorithm based on the description of the practical session"""
    # Démonstration par l'absurde : conversion de (KB ∧ ¬alpha) en forme normale conjonctive (CNF)
    cnf = convert_to_CNF(And(knowledge, Not(query)))

    if isinstance(cnf, And):
        clauses = set(cnf.conjuncts)
    else:
        clauses = {cnf}

    # Si la clause vide est déjà présente dès la conversion CNF
    if Empty() in clauses:
        return True

    # On ignore les clauses tautologiques (du type A ∨ ¬A), toujours vraies et inutiles pour dériver False
    clauses = {c for c in clauses if not is_tautology(c)}
    anciennes_clauses = set()

    while True:
        new_clauses = set()
        clauses_recentes = list(clauses - anciennes_clauses)
        clauses_precedentes = list(anciennes_clauses)

        for i in range(len(clauses_recentes)):
            c1 = clauses_recentes[i]

            # Résolution entre chaque nouvelle clause et les clauses des itérations précédentes
            for c2 in clauses_precedentes:
                resolvents = resolve(c1, c2)
                if Empty() in resolvents:
                    return True
                for r in resolvents:
                    if not is_tautology(r):
                        new_clauses.add(r)

            # Résolution des nouvelles clauses entre elles
            for j in range(i + 1, len(clauses_recentes)):
                c2 = clauses_recentes[j]
                resolvents = resolve(c1, c2)
                if Empty() in resolvents:
                    return True
                for r in resolvents:
                    if not is_tautology(r):
                        new_clauses.add(r)

        # Si aucune nouvelle clause n'a pu être générée, l'implication n'est pas démontrée
        if new_clauses.issubset(clauses):
            return False

        anciennes_clauses = clauses.copy()
        clauses = clauses.union(new_clauses)


def model_check(knowledge, query):
    """Checks if knowledge base entails query."""

    def check_all(knowledge, query, symbols, model):
        """Checks if knowledge base entails query, given a particular model."""

        # If model has an assignment for each symbol
        if not symbols:

            # If knowledge base is true in model, then query must also be true
            if knowledge.evaluate(model):
                return query.evaluate(model)
            return True
        else:

            # Choose one of the remaining unused symbols
            remaining = symbols.copy()
            p = remaining.pop()

            # Create a model where the symbol is true
            model_true = model.copy()
            model_true[p] = True

            # Create a model where the symbol is false
            model_false = model.copy()
            model_false[p] = False

            # Ensure entailment holds in both models
            return (check_all(knowledge, query, remaining, model_true) and
                    check_all(knowledge, query, remaining, model_false))

    # Get all symbols in both knowledge and query
    symbols = set.union(knowledge.symbols(), query.symbols())

    # Check that knowledge entails query
    return check_all(knowledge, query, symbols, dict())
