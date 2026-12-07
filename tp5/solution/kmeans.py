import os
import pandas as pd, numpy as np
from numpy.linalg import norm
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import CountVectorizer

from purity import purity_score


def load_data(csv_file):
    """Load data and return a dataframe with "text"
    and "label" columns

    Args:
        csv_file: path to the input csv file
    """
    # Chargement du fichier CSV (séparateur virgule)
    data_df = pd.read_csv(csv_file, sep=",")

    # Affichage du typage de chaque colonne
    print("Typage des colonnes :")
    print(data_df.dtypes)
    print()

    # Suppression de la colonne "title" inutile pour le clustering
    data_df = data_df.drop(columns=["title"])

    return data_df


def sample(data_df):
    """Sample 700 texts for each label

    Args:
        data_df: data frame with "label" and "text" columns
    """
    # Affichage de la distribution initiale par étiquette
    print("Distribution avant sous-échantillonnage :")
    print(data_df["label"].value_counts())
    print()

    # Sous-échantillonnage équilibré : 700 commentaires par classe (0 et 1)
    sample_df = data_df.groupby("label", group_keys=False).sample(
        n=700, random_state=42
    )

    # Vérification de la distribution après sous-échantillonnage
    print("Distribution après sous-échantillonnage :")
    print(sample_df["label"].value_counts())
    print()
    return sample_df


def preprocess(text_data, option):
    """Preprocess textual data to have numerical vectors

    Args:
        text_data: input textual data as a list
        option: type of encoder to transform categorical data
    """
    if option == "BOW":
        # Construction du vocabulaire et vectorisation en sac de mots (matrice dense)
        vectoriseur = CountVectorizer()
        vectoriseur.fit(text_data)
        data = vectoriseur.transform(text_data).toarray()
    else:
        # Encodage neuronal avec SentenceTransformer ("transformer" ou nom direct du modèle)
        nom_modele = "thenlper/gte-small" if option == "transformer" else option
        modele = SentenceTransformer(nom_modele)
        data = modele.encode(text_data)

    return data


def test_preprocess(option):
    """Test preprocessing methods on similar and dissimilar English sentences

    Args:
        option: type of encoder to transform categorical data
    """
    print('>test du prétraitement')
    data = [
        "She had welcomed my unexpected return as a blessing from heaven.",
        "She had welcomed my return.",
        "She had perceived my unanticipated return as a divine intervention.",
        "She was very happy to see me come back.",
        "She hates my cat, which is unexpected.",
        "She drinks beers, which is a bad habit.",
    ]
    prep_data = preprocess(data, option)
    print(">>>Phrase de départ :", data[0])
    for i in range(1, len(data)):
        print(">>>similarité (échelle de 0 à 1) avec: ", data[i])
        print(">>>\t", np.dot(prep_data[0], prep_data[i]) / (norm(prep_data[0]) * norm(prep_data[i])))
        print()


def cluster(data, nb_cluster, current_iter):
    """Cluster data with k-means
    Return a pair of two objects:
    - predicted labels as a list
    - last trained kmeans object

    Args:
        data: numerical data as a list
        nb_cluster: number of clusters
        current_iter: current iteration
    """
    # Instanciation de KMeans reproductible avec initialisation aléatoire unique
    kmeans = KMeans(
        n_clusters=nb_cluster,
        random_state=42,
        max_iter=current_iter,
        init="random",
        n_init=1,
    )

    # Apprentissage des clusters et prédiction des étiquettes
    preds_label = kmeans.fit_predict(data).tolist()
    return (preds_label, kmeans)


def reduce_2D(data):
    """Reduce dimensions (= columns) of numerical data using PCA to only
    keep first 2 dimensions (the most informative ones)
    Return a pair of two objects:
    - transformed data with only 2 dimensions
    - trained PCA object

    Args:
        data: input data as array
    """
    # Réduction de dimensionnalité par ACP (PCA) vers les 2 composantes principales
    method = PCA(n_components=2, random_state=42)
    data_2d = method.fit_transform(data)

    return (data_2d, method)


def scatter_plot(data_2d, ref_labels, pred_labels, pca, kmeans, file_name):
    """Make scatter plot where reference labels are associated with
    markers and predicted labels with colors
    Save figure as a png file.

    Args:
        data_2d: numerical data with 2 dimensions (columns)
        ref_labels: reference labels as a list for each instance
        pred_labels: labels predicted by kmeans for each instance
        pca: trained PCA object (None if kmeans was directly learned)
        from 2D data)
        kmeans: last trained kmeans object
        file_name: name of the output png file
    """
    # Adaptation from:
    # https://scikit-learn.org/dev/auto_examples/cluster/plot_kmeans_digits.html

    # Step size of the mesh. Decrease to increase the quality of the VQ.
    h = 0.01  # point in the mesh [x_min, x_max]x[y_min, y_max].

    # Plot the decision boundary. For that, we will assign a color to each
    x_min, x_max = data_2d[:, 0].min(), data_2d[:, 0].max()
    y_min, y_max = data_2d[:, 1].min(), data_2d[:, 1].max()
    x_diff = x_max - x_min
    y_diff = y_max - y_min
    x_min, x_max = x_min - h * 10 * x_diff, x_max + h * 10 * x_diff
    y_min, y_max = y_min - h * 10 * y_diff, y_max + h * 10 * y_diff
    xx, yy = np.meshgrid(np.arange(x_min, x_max, h * x_diff), np.arange(y_min, y_max, h * y_diff))

    # Obtain labels for each point in mesh. Use last trained model.
    if pca == None:
        try:
            Z = kmeans.predict(np.c_[xx.ravel(), yy.ravel()])
        except ValueError as e:
            # KMeans.predict() raises a ValueError: Buffer dtype mismatch
            Z = kmeans.predict(np.c_[xx.ravel(), yy.ravel()].astype(np.float32))
            pass
    else:
        inverse_XXYY = (np.c_[xx.ravel(), yy.ravel()] @ pca.components_) + pca.mean_  # revert to original space
        try:
            Z = kmeans.predict(inverse_XXYY)
        except ValueError as e:
            Z = kmeans.predict(inverse_XXYY.astype(np.float32))
            pass

    # Put the result into a color plot
    Z = Z.reshape(xx.shape)

    plt.imshow(
        Z,
        interpolation="nearest",
        extent=(xx.min(), xx.max(), yy.min(), yy.max()),
        cmap=plt.cm.Pastel2,
        aspect="auto",
        origin="lower",
    )

    if pca == None:
        centroids = kmeans.cluster_centers_
    else:
        centroids = pca.transform(kmeans.cluster_centers_)

    # plot instances
    MARKERS = ["+", "o"]
    ar_ref_labels = np.array(ref_labels)
    ar_pred_labels = np.array(pred_labels)
    # for each ref label
    for n in [0, 1]:
        plt.scatter(
            data_2d[:, 0][ar_ref_labels == n],
            data_2d[:, 1][ar_ref_labels == n],
            c=ar_pred_labels[ar_ref_labels == n],
            cmap=plt.cm.Dark2,
            marker=MARKERS[n],
        )

    # Plot the centroids as a white X
    plt.scatter(
        centroids[:, 0],
        centroids[:, 1],
        marker="x",
        s=169,
        linewidths=3,
        color="w",
        zorder=10,
    )
    plt.title(
        "K-means clustering on the textual dataset (PCA-reduced data)\n"
        "Centroids are marked with white cross"
    )
    plt.xlim(x_min, x_max)
    plt.ylim(y_min, y_max)
    plt.xticks(())
    plt.yticks(())
    plt.savefig(file_name)
    plt.clf()


def scores_plot(data_lines):
    """Plot purity lines for each tested configuration and
    save figure in "./plots/plot_purity.png"

    Args:
        data_lines: list of triplets for each configuration
        (list of purity scores, list of iterations, label)
    """
    # Tracé d'une courbe de pureté en fonction des itérations pour chaque configuration
    for purities, iterations, label in data_lines:
        plt.plot(iterations, purities, marker="o", label=label)

    plt.xlabel("Nombre d'itérations")
    plt.ylabel("Score de pureté")
    plt.title("Évolution du score de pureté selon le nombre d'itérations")

    # Affichage de la légende au centre de l'image
    plt.legend(loc="center")

    # Sauvegarde du graphique
    os.makedirs("./plots", exist_ok=True)
    plt.savefig("./plots/plot_purity.png")
    plt.clf()


sample_df = sample(load_data("./data/Test.csv"))

# Récupération des étiquettes de référence sous forme de liste
ref_labels = sample_df["label"].tolist()

# Stockage des scores de pureté et des numéros d'itération pour chaque configuration
purity_config_lst = []

for PREPROCESS_NAME in ["BOW", "thenlper/gte-small"]:
    print("#" * 25)
    print(f">>> Prétraitement: {PREPROCESS_NAME} <<<")
    print("#" * 25)

    test_preprocess(PREPROCESS_NAME)

    model_name_short = PREPROCESS_NAME.replace("/", "-")
    SUB_DIR = f"./plots/{model_name_short}"
    os.makedirs(SUB_DIR, exist_ok=True)

    text_data = preprocess(sample_df["text"].tolist(), PREPROCESS_NAME)
    text_data_2D, pca = reduce_2D(text_data)

    for NBR_CLUSTER in [2, 4]:
        print("> Nombre de clusters:", NBR_CLUSTER)

        purity_data, purity_data_2D, iter_data = [], [], []

        for current_iter in [1, 2, 4, 6, 8, 10]:
            print("> Itération n°", current_iter)

            # 1) Clustering sur toutes les dimensions puis réduction PCA pour visualiser
            preds, kmeans = cluster(text_data, NBR_CLUSTER, current_iter)
            # 2) Clustering directement sur les 2 premières dimensions issues de la PCA
            preds_2d, kmeans_2d = cluster(text_data_2D, NBR_CLUSTER, current_iter)

            # Calcul des scores de pureté pour les deux configurations
            purete = purity_score(ref_labels, preds)
            purete_2d = purity_score(ref_labels, preds_2d)

            purity_data.append(purete)
            purity_data_2D.append(purete_2d)
            iter_data.append(current_iter)
            print(f"  Pureté (toutes dimensions) : {purete:.4f} | Pureté (PCA 2D) : {purete_2d:.4f}")

            # Génération des nuages de points pour les deux configurations
            img_model = f"{SUB_DIR}/plot_MODEL={model_name_short}_N={NBR_CLUSTER}_STEP={current_iter}.png"
            img_model_2D = f"{SUB_DIR}/plot_MODEL={model_name_short}2D_N={NBR_CLUSTER}_STEP={current_iter}_2D.png"
            scatter_plot(text_data_2D, ref_labels, preds, pca, kmeans, img_model)
            scatter_plot(text_data_2D, ref_labels, preds_2d, None, kmeans_2d, img_model_2D)

        purity_config_lst.append((purity_data, iter_data, f"{model_name_short}_N={NBR_CLUSTER}"))
        purity_config_lst.append((purity_data_2D, iter_data, f"{model_name_short}2D_N={NBR_CLUSTER}"))

scores_plot(purity_config_lst)
