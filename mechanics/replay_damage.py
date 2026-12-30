"""Record first activation by cell, orientation and mode without changing the solver."""
from extend_coupons import Trace, coupon, out, json, np, ProcessPoolExecutor

class SpatialTrace(Trace):
    def equilibrium(self, flags, positive):
        if not self.trace:
            self.first = np.zeros(flags.shape, dtype=np.uint16)
            assert not flags.any()
        self.first[flags & (self.first == 0)] = len(self.trace)
        assert np.array_equal(self.first > 0, flags)
        return super().equilibrium(flags, positive)

def replay(level):
    ref = json.loads((out/f'extended_{level}.json').read_text())
    model = SpatialTrace(*coupon(level,12))
    result = model.run(limit=3., drop=float(np.nextafter(1.,0.)))
    assert result['status'] == 'limit'
    np.testing.assert_allclose(result['history'], ref['history'], rtol=1e-8, atol=1e-9)
    np.testing.assert_array_equal(model.trace, ref['mode_history'])
    first = np.zeros((1600*level**2,3,4), dtype=np.uint16)
    first[model.e,model.a] = model.first
    path = out/f'activation_{level}.npz'
    tmp = path.with_suffix('.tmp.npz')
    np.savez_compressed(tmp, first=first)
    tmp.replace(path)
    print(level, result['updates'], flush=True)

if __name__ == '__main__':
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(replay,[1,2,4]))
