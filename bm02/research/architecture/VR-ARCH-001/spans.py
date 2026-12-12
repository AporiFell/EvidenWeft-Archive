# Diagnostic only. Same schedule and dependency rules in both arms.
SPANS = {
    'M08': [(29700, 30300), (29000, 29000), (30500, 30500)],
    'M03': [(8000, 10000), (18000, 20000), (12000, 12000)],
    'M02': [(0, 200), (14000, 15000), (29400, 29960)],
    'M05': [(0, 200), (7500, 8000), (21900, 22100)],
}


def dimensions(material):
    return ['D1','D3'] if material == 'M08' else ['D1','D3','D5']
