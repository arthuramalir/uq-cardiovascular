from scipy.io import loadmat

# Load the file
data = loadmat("C:\\Users\\ARTHUR AMALIR\\OneDrive\\Documents\\1.ColumbiaClasses\\S2\\FEM II\\PROJET\\CODE\\dataset_simulatedpressurenbloodflows\\pwdb_4374_reference_v2.mat")

# View all variable names (keys)
print(data.keys())