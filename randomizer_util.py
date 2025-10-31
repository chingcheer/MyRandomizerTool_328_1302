import random

def generate_random_vector(min_x, max_x, min_y, max_y, min_z, max_z):

    rand_x = random.uniform(min_x, max_x)
    rand_y = random.uniform(min_y, max_y)
    rand_z = random.uniform(min_z, max_z)

    return {'x': rand_x, 'y': rand_y, 'z': rand_z}

    