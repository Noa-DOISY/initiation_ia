# Imports
from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination
from pgmpy.factors.discrete import State
from pgmpy.sampling import BayesianModelSampling


# ---------Create nodes and conditional probability distribution ------

def get_probs_gene_ancestor(varName):
    """
    Builds a conditional probability distribution (TabularCPD)
    using a priori probabilities, for a variable gene with no
    parents

    Parameter
    ----------
    varName : name of the variable (String)
    """
    # Probabilités a priori P(Gene) d'après la Figure 1a :
    # P(G=2) = 0.01, P(G=1) = 0.03, P(G=0) = 0.96
    cpd = TabularCPD(
        variable=varName,
        variable_card=3,
        values=[[0.01], [0.03], [0.96]],
        state_names={varName: [2, 1, 0]}
    )
    return cpd


def get_probs_trait(varName, evidenceName):
    """
    Builds a conditional probability distribution (TabularCPD)
    for traits given the number of genes

    Parameters
    ----------
    varName : name of the traits variable (String)
    evidenceName: name of the evidence gene variable (String)
    """
    # Probabilités conditionnelles P(Trait | Gene) d'après la Figure 1b :
    # Pour G = 2, 1, 0 :
    # P(Trait='oui' | G) = [0.65, 0.56, 0.01]
    # P(Trait='non' | G) = [0.35, 0.44, 0.99]
    cpd = TabularCPD(
        variable=varName,
        variable_card=2,
        values=[
            [0.65, 0.56, 0.01],
            [0.35, 0.44, 0.99]
        ],
        evidence=[evidenceName],
        evidence_card=[3],
        state_names={
            varName: ['oui', 'non'],
            evidenceName: [2, 1, 0]
        }
    )
    return cpd


# constant defining mutation probability of a gene
prob_mutation = 0.01


def get_probs_heredity1(geneParent):
    """
    Computes probability of inheriting 1 gene from
    a given parent:
    P(Gene_{inherited chromosome}|Gene_{parent})

    Parameter
    ----------
    geneParent: number of genes (0, 1 or 2) of the
    parent (father or mother)
    """
    # Cas 1 : le parent possède 2 copies mutées -> il transmet forcément une copie mutée,
    # qui reste mutée sauf si elle subit une mutation inverse (probabilité 1 - prob_mutation = 0.99).
    if geneParent == 2:
        return 1.0 - prob_mutation
    # Cas 2 : le parent possède 1 copie mutée et 1 copie saine -> il a 50% de chances de
    # transmettre la copie mutée (qui ne mute pas : 1 - prob_mutation) et 50% de chances de
    # transmettre la copie saine (qui mute en version défectueuse : prob_mutation).
    # On obtient donc : 0.5 * (1 - prob_mutation) + 0.5 * prob_mutation = 0.5.
    elif geneParent == 1:
        return 0.5 * (1.0 - prob_mutation) + 0.5 * prob_mutation
    # Cas 3 : le parent possède 0 copie mutée -> il transmet une copie saine,
    # qui ne devient mutée que si elle subit une mutation (probabilité prob_mutation = 0.01).
    elif geneParent == 0:
        return prob_mutation
    else:
        raise ValueError(f"Nombre de gènes invalide : {geneParent} (attendu : 0, 1 ou 2)")


def get_probs_gene(varNameChild, evidenceNameFather, evidenceNameMother):
    """
    Builds a conditional probability distribution (TabularCPD)
    for the number of genes of a child given the number of genes
    of each of the parents

    Parameters
    ----------
    varNameChild : name of the child gene variable (String)
    evidenceNameFather : name of the father gene variable (String)
    evidenceNameMother : name of the mother gene variable (String)
    """
    parent_states = [2, 1, 0]

    row_2 = []
    row_1 = []
    row_0 = []

    # L'ordre des colonnes dans TabularCPD fait varier le second parent (mère)
    # le plus rapidement pour chaque état du premier parent (père) :
    # (2,2), (2,1), (2,0), (1,2), (1,1), (1,0), (0,2), (0,1), (0,0)
    for g_pere in parent_states:
        p_pere = get_probs_heredity1(g_pere)  # Proba que le père transmette un allèle muté
        for g_mere in parent_states:
            p_mere = get_probs_heredity1(g_mere)  # Proba que la mère transmette un allèle muté

            # Enfant = 2 allèles mutés : les deux parents transmettent un allèle muté
            row_2.append(p_pere * p_mere)

            # Enfant = 1 allèle muté : un seul des deux parents transmet un allèle muté
            row_1.append(p_pere * (1.0 - p_mere) + (1.0 - p_pere) * p_mere)

            # Enfant = 0 allèle muté : aucun des deux parents ne transmet d'allèle muté
            row_0.append((1.0 - p_pere) * (1.0 - p_mere))

    cpd = TabularCPD(
        variable=varNameChild,
        variable_card=3,
        values=[row_2, row_1, row_0],
        evidence=[evidenceNameFather, evidenceNameMother],
        evidence_card=[3, 3],
        state_names={
            varNameChild: [2, 1, 0],
            evidenceNameFather: [2, 1, 0],
            evidenceNameMother: [2, 1, 0]
        }
    )
    return cpd

#  +----------------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
#  | Gene_Father    |  2  |  2  |  2  |  1  |  1  |  1  |  0  |  0  |  0  |
#  +----------------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
#  | Gene_Mother    |  2  |  1  |  0  |  2  |  1  |  0  |  2  |  1  |  0  |
#  +----------------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
#  | Gene_Child=2   | 0.9801 0.495 0.0099 0.495 0.25 0.005 0.0099 0.005 0.0001 |
#  +----------------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
#  | Gene_Child=1   | 0.0198 0.500 0.9802 0.500 0.50 0.495 0.9802 0.495 0.0198 |
#  +----------------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
#  | Gene_Child=0   | 0.0001 0.005 0.0099 0.005 0.25 0.500 0.0099 0.500 0.9801 |
#  +----------------+-----+-----+-----+-----+-----+-----+-----+-----+-----+


#--------------------Create a Bayesian Network for family n°1 --------------------------------

# model1 = DiscreteBayesianNetwork()
# model1.add_cpds()
# model1.check_model()

# viz = model1.to_graphviz()
# viz.draw('family1.png', prog='dot')


#--------------------Inference for family n°1 --------------------------------

# Exact inference
# infer = VariableElimination(model1)

# Calculate predictions based on the evidence provided by the Trait variables

# Calculate predictions based on the evidence provided by the Trait variables and knowing that Jessica and Alia have resp. 1 and 2 genes

# Approximate inference


#--------------------Create a Bayesian Network for family n°2 --------------------------------

lstP = ['Charles', 'Diana', 'Michael', 'Carole', 'Harry', 'Meghan', 'William', 'Katherine', 'Philippa',
        'Archie', 'Liliet', 'George', 'Charlotte', 'Louis']

# model2 = DiscreteBayesianNetwork()
# model2.add_cpds()
# model2.check_model()

# viz = model2.to_graphviz()
# viz.draw('family2.png', prog='dot')

#--------------------Inference for family n°2 --------------------------------

# Exact inference
# infer = VariableElimination(model2)
dicT = {'T_Charles': 'oui', 'T_Diana': 'non', 'T_Michael': 'non', 'T_Carole': 'non',
        'T_Harry': 'non', 'T_Meghan': 'non', 'T_William': 'non', 'T_Katherine': 'non', 'T_Philippa': 'oui',
        'T_Archie': 'oui', 'T_Liliet': 'non', 'T_George': 'non', 'T_Charlotte': 'non', 'T_Louis': 'oui'}

# Calculate predictions based on the evidence provided by the Trait variables

# Calculate predictions based on the evidence provided by the Trait variables and knowing that Katherine has no gene
