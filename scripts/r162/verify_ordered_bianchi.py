"""Independent numerical checks for the finite-screen Bianchi-I transfer."""
import json

import numpy as np
from numpy.linalg import norm
from scipy.integrate import quad, solve_ivp
from scipy.linalg import expm_frechet
from scipy.spatial.transform import Rotation

from scripts.r162.ordered_bianchi_optics import optical_log_shape, pressure_response_weights


def comm(left, right):
    return left @ right - right @ left


def run_checks():
    a = np.diag([1., -1., 0.])
    b = np.array([[0., 1., 0.], [1., 0., 0.], [0., 0., 0.]])
    rates = np.stack([a, b])
    def two_pulse(eps):
        return optical_log_shape(eps * rates, [1., 1.])[0]
    cubic = comm(a, comm(a,b))/3 + comm(b, comm(a,b))/6
    amplitudes = np.array([.1, .05, .025, .0125])
    first = np.array([norm(two_pulse(e)-e*(a+b)) for e in amplitudes])
    third = np.array([norm(two_pulse(e)-e*(a+b)-e**3*cubic) for e in amplitudes])
    order1 = np.log2(first[:-1] / first[1:])
    order3 = np.log2(third[:-1] / third[1:])
    assert min(order1) > 2.98 and min(order3) > 4.98
    odd = norm(two_pulse(-.4) + two_pulse(.4))
    assert odd < 5e-14
    r = Rotation.from_rotvec([0.2, -0.8, .9]).as_matrix()
    rotation = norm(optical_log_shape(r @ rates @ r.T, [.4, .4])[0]
                    - r @ two_pulse(.4) @ r.T)
    assert rotation < 1e-13
    commuting = norm(optical_log_shape([a,-2*a], [.4,.3])[0]+.2*a)
    empty, condition = optical_log_shape(np.empty((0, 3, 3)), [])
    assert commuting < 5e-15 and norm(empty) == 0 and condition == 1.
    extreme_units = optical_log_shape([1.e308*a], [1.e-308])[0]
    assert norm(extreme_units-a) < 2e-14
    for bad, dt in [(np.stack([np.eye(3)]),[.1]),(rates,[-1.,1.]),
                     (rates*[np.nan], [1.,1.]),(rates,[1.,1.,2.]),
                     (np.stack([100.*a]),[1.])]:
        try:
            optical_log_shape(bad, dt)
        except ValueError:
            continue
        raise AssertionError("accepted invalid or numerically unresolved input")

    # A coordinate metric independent of the shear-transfer construction.
    # Here ao=1 and h_o=I; inversely squared temperature predicts X=-U_e
    # directly from conserved coordinate momenta, regardless of interior axes.
    # Time below is in one reference time unit.
    def u(t):
        return .37*(1-t)*a + .91*t*(1-t)*b
    def h_and_k(t):
        d = -.37*a + .91*(1-2*t)*b
        shape, derivative = expm_frechet(2*u(t), 2*d)
        return shape, .5*np.linalg.solve(shape, derivative)
    def coframe_rhs(t, flat):
        _, k = h_and_k(t)
        return (flat.reshape(3,3) @ k).ravel()
    coframe = solve_ivp(coframe_rhs, (1.,0.), np.eye(3).ravel(),
                        dense_output=True, atol=2e-13, rtol=2e-12, method="DOP853")
    assert coframe.success
    forward_errors = []
    for count in (16,32,64,128):
        midpoints = (np.arange(count)+.5)/count
        rates = []
        for t in midpoints:
            frame = coframe.sol(t).reshape(3,3)
            h, k = h_and_k(t)
            assert norm(frame.T@frame-h) < 5e-11
            rates.append(frame @ k @ np.linalg.inv(frame))
        pred, _ = optical_log_shape(rates, np.full(count,1/count))
        forward_errors.append(norm(pred+u(0)))
    assert min(np.log2(np.array(forward_errors[:-1])/forward_errors[1:])) > 1.98
    # Smooth forced histories, a^3=exp(gamma*(t-1)), final shear S.
    # kappa*pi(t)=p*B/a^3 gives Delta=-p*(1-t)*B/a^3 exactly.
    s, p, gamma = .23*a, .18, .24
    def radial(t):
        return np.exp(gamma*(1-t))
    def j(t):
        return np.exp(gamma)*(-np.expm1(-gamma*t))/gamma
    def forced_rhs(t, flat):
        return (radial(t)*(s-p*(1-t)*b) @ flat.reshape(3,3)).ravel()
    forced = solve_ivp(forced_rhs,(0.,1.),np.eye(3).ravel(),rtol=2e-13,atol=2e-14,method="DOP853")
    assert forced.success
    deformation=forced.y[:,-1].reshape(3,3)
    vals, vec=np.linalg.eigh(deformation @ deformation.T)
    obs=(vec*(np.log(vals)/2))@vec.T
    defect = norm(obs-j(1)*s,2)
    spread = np.ptp(np.linalg.eigvalsh(s))
    bound=quad(lambda t: np.exp(spread*j(t))*radial(t)*p*(1-t)*norm(b,2),0.,1.)[0]
    assert 0 < defect < bound
    # The first-order response is compared with a centered variation of the
    # nonlinear histories; the nuisance background and endpoint shear are fixed.
    def forced_shape(epsilon):
        def rhs(t, flat):
            return (radial(t)*(s-epsilon*(1-t)*b) @ flat.reshape(3,3)).ravel()
        out = solve_ivp(rhs,(0.,1.),np.eye(3).ravel(),rtol=2e-13,atol=2e-14,method="DOP853")
        assert out.success
        left, sv, _ = np.linalg.svd(out.y[:,-1].reshape(3,3))
        return (left * np.log(sv)) @ left.T
    eps = 1.e-4
    numerical_gradient = (forced_shape(eps)-forced_shape(-eps))/(2*eps)
    J = j(1.)
    rates_at_o=np.diag(s)
    kernel_gradient = -J*quad(
        lambda t: pressure_response_weights(rates_at_o,J,j(t)/J)[0,1],0.,1.)[0]*b
    gradient_error=norm(kernel_gradient-numerical_gradient)
    assert gradient_error < 5e-9
    grid = np.linspace(0, 1, 41)
    for splitting in (0.,1e-13,.5,1000.):
        weights = pressure_response_weights([splitting,-splitting,0.],1.,grid)
        assert np.all(weights>=0) and np.max(weights-grid[:,None,None]) < 2e-15
        assert np.all(weights[0]==0) and np.all(weights[-1]==1)
        assert np.array_equal(weights[:,0,0],grid)
    return {"schema":1, "kind":"conditional_forward_model_only",
            "two_pulse_cubic":cubic.tolist(),"amplitudes":amplitudes.tolist(),
            "linear_residual_orders":order1.tolist(), "cubic_residual_orders":order3.tolist(),
            "sign_reversal_error":odd,"rotation_error":rotation,"commuting_error":commuting,
            "coordinate_metric_midpoint_errors":forward_errors,
            "kernel_gradient_finite_difference_error":gradient_error,
            "cross_axis_half_clock_fraction_at_splitting_2":float(pressure_response_weights([1.,-1.,0.],1.,.5)[0,1]),
            "forced_operator_norm_defect":defect,"pressure_upper_bound":bound}


if __name__ == "__main__":
    print(json.dumps(run_checks(),indent=2,allow_nan=False))
