"""
Computation of purity score with sklearn.
"""

#!/usr/bin/env python
# -*- coding: utf-8 -*-

from sklearn.metrics.cluster import contingency_matrix
import numpy as np

def purity_score(y_true, y_pred):
    """Purity score

    To compute purity, each cluster is assigned to the class which is
    most frequent in the cluster [1], and then the accuracy of this
    assignment is measured by counting the number of correctly
    assigned documents and dividing by the number of documents.  We
    suppose here that the ground truth labels are integers, the same
    with the predicted clusters i.e the clusters index.

    Args:
        y_true(np.ndarray): n*1 matrix Ground truth labels
        y_pred(np.ndarray): n*1 matrix Predicted clusters
    
    Returns:
        float: Purity score
    
    References:
        [1] https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-clustering-1.html

    """

     # Build contingency matrix: row=y_true class, col=y_pred cluster
    matrix = contingency_matrix(y_true, y_pred)

     # Sum the count of the most frequent class in each cluster and divide by N
    return np.sum(np.amax(matrix, axis=0)) / np.sum(matrix)
