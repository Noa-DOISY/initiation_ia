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


#--------------------Create a Bayesian Network for family n°1 --------------------------------

print("=== Famille n°1 ===")
membres_famille1 = ['Leto', 'Jessica', 'Paul', 'Alia']

model1 = DiscreteBayesianNetwork()

# Relations d'hérédité entre parents (Leto, Jessica) et enfants (Paul, Alia)
model1.add_edges_from([
    ('G_Leto', 'G_Paul'),
    ('G_Jessica', 'G_Paul'),
    ('G_Leto', 'G_Alia'),
    ('G_Jessica', 'G_Alia')
])

# Relations entre le nombre de gènes mutés G_p et le trait observé T_p
for personne in membres_famille1:
    model1.add_edge('G_' + personne, 'T_' + personne)

# Distributions des gènes (ancêtres et enfants)
cpd_leto = get_probs_gene_ancestor('G_Leto')
cpd_jessica = get_probs_gene_ancestor('G_Jessica')
cpd_paul = get_probs_gene('G_Paul', 'G_Leto', 'G_Jessica')
cpd_alia = get_probs_gene('G_Alia', 'G_Leto', 'G_Jessica')

# Distributions des traits pour chaque membre
cpd_traits_f1 = [
    get_probs_trait('T_' + personne, 'G_' + personne)
    for personne in membres_famille1
]

model1.add_cpds(
    cpd_leto, cpd_jessica,
    cpd_paul, cpd_alia,
    *cpd_traits_f1
)

print("Vérification model1.check_model() :", model1.check_model())

try:
    viz1 = model1.to_graphviz()
    viz1.draw('family1.png', prog='dot')
    print("Graphe exporté dans 'family1.png'.")
except Exception as err:
    print(f"Export graphique 'family1.png' ignoré (Graphviz/pygraphviz indisponible : {err})")


#--------------------Inference for family n°1 --------------------------------

# Exact inference
infer1 = VariableElimination(model1)

# Question 2 : Prédiction de G_Paul sachant les valeurs observées de T pour toute la famille
# (Figure 3 : Jessica* et Alia* présentent le trait 'oui', Leto et Paul ont 'non')
evidence_traits_f1 = {
    'T_Leto': 'non',
    'T_Jessica': 'oui',
    'T_Paul': 'non',
    'T_Alia': 'oui'
}

res_f1_q2 = infer1.query(variables=['G_Paul'], evidence=evidence_traits_f1)
print("\n[Famille 1 - Q2] Inférence exacte P(G_Paul | T) :")
print(res_f1_q2)

# Question 3 : Prédiction de G_Paul sachant T ainsi que G_Jessica = 1 et G_Alia = 2
evidence_complete_f1 = {
    **evidence_traits_f1,
    'G_Jessica': 1,
    'G_Alia': 2
}

res_f1_q3 = infer1.query(variables=['G_Paul'], evidence=evidence_complete_f1)
print("\n[Famille 1 - Q3] Inférence exacte P(G_Paul | T, G_Jessica=1, G_Alia=2) :")
print(res_f1_q3)

# Question 4 : Inférence approchée par échantillonnage (rejection sampling)
sampler1 = BayesianModelSampling(model1)
evidence_states_f1 = [
    State(var=nom_var, state=val)
    for nom_var, val in evidence_complete_f1.items()
]

nb_echantillons = 5000
print(f"\n[Famille 1 - Q4] Échantillonnage à rejet en cours ({nb_echantillons} échantillons valides à collecter)...")
echantillons_f1 = sampler1.rejection_sample(evidence=evidence_states_f1, size=nb_echantillons)
comptage_paul = echantillons_f1['G_Paul'].value_counts()

print(f"\n[Famille 1 - Q4] Inférence approchée par échantillonnage ({nb_echantillons} échantillons retenus) :")
for nb_genes in [2, 1, 0]:
    proba_approx = comptage_paul.get(nb_genes, 0) / len(echantillons_f1)
    print(f"  P(G_Paul = {nb_genes} | T, G_Jessica=1, G_Alia=2) ≈ {proba_approx:.4f}")


#--------------------Create a Bayesian Network for family n°2 --------------------------------

print("\n=== Famille n°2 ===")
lstP = ['Charles', 'Diana', 'Michael', 'Carole', 'Harry', 'Meghan', 'William', 'Katherine', 'Philippa',
        'Archie', 'Liliet', 'George', 'Charlotte', 'Louis']

# Personnes sans parents connus dans l'arbre généalogique (Figure 4)
ancetres_f2 = ['Charles', 'Diana', 'Michael', 'Carole', 'Meghan']

# Relations de filiation : enfant -> (père, mère) d'après la Figure 4
parents_f2 = {
    'Harry': ('Charles', 'Diana'),
    'William': ('Charles', 'Diana'),
    'Katherine': ('Michael', 'Carole'),
    'Philippa': ('Michael', 'Carole'),
    'Archie': ('Harry', 'Meghan'),
    'Liliet': ('Harry', 'Meghan'),
    'George': ('William', 'Katherine'),
    'Charlotte': ('William', 'Katherine'),
    'Louis': ('William', 'Katherine'),
}

model2 = DiscreteBayesianNetwork()

# Ajout des arcs d'hérédité génétique (G_pere -> G_enfant et G_mere -> G_enfant)
for enfant, (pere, mere) in parents_f2.items():
    model2.add_edge('G_' + pere, 'G_' + enfant)
    model2.add_edge('G_' + mere, 'G_' + enfant)

# Ajout des arcs entre gène et trait (G_personne -> T_personne) pour les 14 personnes
for personne in lstP:
    model2.add_edge('G_' + personne, 'T_' + personne)

# Création de toutes les tables de probabilités (CPDs)
cpds_f2 = []

for ancetre in ancetres_f2:
    cpds_f2.append(get_probs_gene_ancestor('G_' + ancetre))

for enfant, (pere, mere) in parents_f2.items():
    cpds_f2.append(get_probs_gene('G_' + enfant, 'G_' + pere, 'G_' + mere))

for personne in lstP:
    cpds_f2.append(get_probs_trait('T_' + personne, 'G_' + personne))

model2.add_cpds(*cpds_f2)

print("Vérification model2.check_model() :", model2.check_model())

try:
    viz2 = model2.to_graphviz()
    viz2.draw('family2.png', prog='dot')
    print("Graphe exporté dans 'family2.png'.")
except Exception as err:
    print(f"Export graphique 'family2.png' ignoré (Graphviz/pygraphviz indisponible : {err})")


#--------------------Inference for family n°2 --------------------------------

# Exact inference
infer2 = VariableElimination(model2)
dicT = {'T_Charles': 'oui', 'T_Diana': 'non', 'T_Michael': 'non', 'T_Carole': 'non',
        'T_Harry': 'non', 'T_Meghan': 'non', 'T_William': 'non', 'T_Katherine': 'non', 'T_Philippa': 'oui',
        'T_Archie': 'oui', 'T_Liliet': 'non', 'T_George': 'non', 'T_Charlotte': 'non', 'T_Louis': 'oui'}

# Question 1 : Prédiction de G pour George et pour Liliet sachant les traits observés dicT
res_george_q1 = infer2.query(variables=['G_George'], evidence=dicT)
res_liliet_q1 = infer2.query(variables=['G_Liliet'], evidence=dicT)

print("\n[Famille 2 - Q1] Inférence exacte P(G_George | dicT) :")
print(res_george_q1)

print("\n[Famille 2 - Q1] Inférence exacte P(G_Liliet | dicT) :")
print(res_liliet_q1)

# Question 2 : Prédiction de G pour George et pour Liliet sachant dicT et G_Katherine = 0
evidence_katherine_saine = {
    **dicT,
    'G_Katherine': 0
}

res_george_q2 = infer2.query(variables=['G_George'], evidence=evidence_katherine_saine)
res_liliet_q2 = infer2.query(variables=['G_Liliet'], evidence=evidence_katherine_saine)

print("\n[Famille 2 - Q2] Inférence exacte P(G_George | dicT, G_Katherine=0) :")
print(res_george_q2)

print("\n[Famille 2 - Q2] Inférence exacte P(G_Liliet | dicT, G_Katherine=0) :")
print(res_liliet_q2)
