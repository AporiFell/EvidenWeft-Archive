"""Check mutation, independent directions, and known acceptance/abstention controls."""
import json
from hashlib import sha256

import cv2
import numpy as np

from phase_graph import Scope, gate, spectral_edge


def signature(offset, response, matrix):
    return {'offset':[float(x).hex() for x in offset],'response':float(response).hex(),
            'matrix':None if matrix is None else matrix.tobytes().hex()}


def main():
    cv2.setNumThreads(1)
    scope = Scope((180,320))
    rng = np.random.default_rng(12009)
    image = rng.integers(0,256,scope.shape,dtype=np.uint8)
    blank = np.zeros_like(image)
    stripe = np.tile(np.array([0,64,0,64],dtype=np.uint8),80)[None,:].repeat(180,axis=0)
    pairs = {'small_shift':(image,np.roll(image,(2,3),axis=(0,1))),
             'large_shift':(image,np.roll(image,(-23,17),axis=(0,1))),
             'blank':(blank,blank),'periodic_pattern':(stripe,np.roll(stripe,1,axis=1)),
             'random_pair':(image,rng.integers(0,256,scope.shape,dtype=np.uint8))}
    cfg = {'min_phase':0.15,'max_registration_px':12}
    results = {}
    for label,(a,b) in pairs.items():
        directions = []
        for left,right in ((a,b),(b,a)):
            p,q=scope.prepare(left),scope.prepare(right)
            f,g=scope.spectrum(left),scope.spectrum(right)
            shared=(p,q,f,g)
            expected_hashes=[sha256(x.tobytes()).hexdigest() for x in shared]
            raw = [scope.native_edge(left,right),cv2.phaseCorrelate(p,q),spectral_edge(f,g)]
            outcomes=[signature(offset,response,gate(offset,response,cfg)) for offset,response in raw]
            assert expected_hashes==[sha256(x.tobytes()).hexdigest() for x in shared]
            assert outcomes[0]==outcomes[1]==outcomes[2],(label,outcomes)
            directions.append(outcomes[0])
        results[label]=directions
    original=[image.astype(np.float32),np.flip(image,1).astype(np.float32)]
    copies=[array.copy() for array in original]
    cv2.phaseCorrelate(*copies,scope.taper)
    mutated=[not np.array_equal(old,new) for old,new in zip(original,copies,strict=True)]
    assert mutated == [True, True]
    assert all(d['matrix'] for d in results['small_shift'])
    assert all(d['matrix'] is None for key in ('large_shift','blank') for d in results[key])
    print(json.dumps({'registered_controls':results,'direction_count':sum(len(value) for value in results.values()),
                      'raw_cast_inputs_modified_by_native_with_taper':mutated,
                      'shared_array_hashes_unchanged':True},indent=2))


if __name__=='__main__':
    main()
