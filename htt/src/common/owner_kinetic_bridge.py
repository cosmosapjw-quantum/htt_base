"""Historical H/He owner ledgers and cancellation-free fixed-clock opacity import.

P,C,R,D per H; rates proper seconds and cm^-3. Source snapshots are not the
implicit-stage quadrature used by the owner. No live geometry/chemistry closure.
"""
import numpy as np
from scipy.integrate import solve_ivp
from common.physical_memory_budget import collision_action
from common.opacity_memory_kernel import _initial

def charge(x,fhe):
    x=np.asarray(x,float)
    return x[...,0]+fhe*(x[...,1]+2*x[...,2])
def net_events(P,C,R,D):
    J=np.asarray(P)+np.asarray(C)-np.asarray(R)
    J=J.copy();J[...,1]-=D
    return J
def ledger_closure(x,fhe,P,C,R,D,N,S,A,B):
    x=np.asarray(x,float);J=net_events(P,C,R,D);J=J-J[0]
    expected=np.column_stack([J[:,0],J[:,1]-J[:,2],J[:,2]])
    actual=(x-x[0])*np.array([1.,fhe,fhe])
    de=charge(x,fhe)-charge(x[0],fhe)
    stock=(N-N[0])-((S-S[0])-(A-A[0])-(B-B[0]))
    absres=(A-A[0])-np.sum(P-P[0],axis=1)
    return {"max_species_abs":float(np.max(abs(actual-expected))),"max_charge_abs":float(np.max(abs(de-J.sum(1)))),
            "max_photon_abs":float(np.max(abs(stock))),"max_absorption_abs":float(np.max(abs(absres))),
            "terminal_species_residual":(actual-expected)[-1].tolist(),"terminal_charge_residual":float((de-J.sum(1))[-1]),
            "terminal_photon_residual":float(stock[-1]),"terminal_absorption_residual":float(absres[-1])}
def point_rates(x,fhe,ne,gamma,rates):
    x=np.asarray(x,float);ne=np.asarray(ne,float);g=np.asarray(gamma,float);rates=np.asarray(rates,float)
    h,y,z=x.T
    absorbers=np.column_stack([1-h,fhe*(1-y-z),fhe*y]);ions=np.column_stack([h,fhe*y,fhe*z])
    if min(absorbers.min(),ions.min(),ne.min(),g.min(),rates.min())<-1e-14:raise ValueError("negative population or rate")
    return absorbers*g,ne[:,None]*absorbers*rates[:,:3],ne[:,None]*ions*rates[:,3:6],ne*ions[:,1]*rates[:,6]
def depth_project(delta,depth_per_xe,template):
    delta=np.asarray(delta,float);d=np.asarray(depth_per_xe,float);v=np.asarray(template,float)
    if delta.shape!=d.shape or delta.shape!=v.shape or d@v<=0:raise ValueError("invalid depth projection")
    return delta-v*((d@delta)/(d@v))

def scaled_difference(c,table,delta,Y,rtol=2e-11,max_step=.015,linear=False):
    """delta columns = actual absolute nodal xe contrast. Return exact finite
    differences or first-order tangent, scaled internally before integration."""
    table=np.asarray(table,float);D=np.asarray(delta,float);s=c["system"]
    if D.ndim!=2 or D.shape[0]!=len(table) or not np.array_equal(table,s["table"]) or not np.isfinite(D).all() or np.min(table[:,1])<=0:raise ValueError("source mismatch")
    if not linear and np.min(table[:,1,None]+D)<=0:raise ValueError("negative perturbed opacity")
    y=_initial(c,np.asarray(Y).reshape(-1,1))[:,0];n=len(y);p=D.shape[1]
    a=np.max(abs(D/table[:,1,None]),axis=0);safe=np.where(a>0,a,1.)
    ds=D/safe;z=np.zeros((n,p+1),complex);z[:,0]=y
    def rhs(t,flat):
        v=flat.reshape(n,p+1);b=s["rhs"](t,v)
        xe=np.interp(t,table[:,0],table[:,1])
        f=np.array([np.interp(t,table[:,0],ds[:,i])/xe for i in range(p)])
        if linear:base=np.broadcast_to(v[:,[0]],(n,p))
        else:base=v[:,[0]]+v[:,1:]*a
        b[:,1:]+=collision_action(c,t,base)*f
        return b.ravel()
    sol=solve_ivp(rhs,(0.,table[-1,0]),z.ravel(),method="DOP853",rtol=rtol,atol=rtol/100,max_step=max_step)
    if not sol.success or not np.isfinite(sol.y).all():raise RuntimeError(sol.message)
    end=sol.y[:,-1].reshape(n,p+1)
    return {"base":end[:,0],"difference":end[:,1:]*a,"scaled":end[:,1:],"amplitude":a,"nfev":int(sol.nfev),"max_endpoint_constraint":float(np.max(abs(s["constraint"](table[-1,0],end))))}

def paired_difference(c,table,even,odd,Y,rtol=2e-11,max_step=.015):
    """Exact finite paired opacity response without subtracting plus/minus skies.

    even = ((xe_plus-xe0)+(xe_minus-xe0))/2; odd = (xe_plus-xe_minus)/2.
    E=(y_plus+y_minus)/2-y0, O=(y_plus-y_minus)/2, internally normalized.
    """
    tab=np.asarray(table,float);E=np.asarray(even,float);O=np.asarray(odd,float);s=c["system"]
    if E.ndim!=2 or O.shape!=E.shape or E.shape[0]!=len(tab) or not np.array_equal(tab,s["table"]) or np.min(tab[:,1])<=0 or not np.isfinite(E).all() or not np.isfinite(O).all():raise ValueError("source mismatch")
    if np.min(tab[:,1,None]+E+O)<=0 or np.min(tab[:,1,None]+E-O)<=0:raise ValueError("negative paired opacity")
    y=_initial(c,np.asarray(Y).reshape(-1,1))[:,0];n=len(y);p=E.shape[1]
    ae=np.max(abs(E/tab[:,1,None]),axis=0);ao=np.max(abs(O/tab[:,1,None]),axis=0)
    se=np.maximum(ae,ao**2);se=np.where(se>0,se,1.);so=np.where(ao>0,ao,1.)
    En=E/se;On=O/so
    z=np.zeros((n,1+2*p),complex);z[:,0]=y
    def rhs(t,flat):
        v=flat.reshape(n,1+2*p);b=s["rhs"](t,v);ev=v[:,1:1+p];ov=v[:,1+p:]
        xe=np.interp(t,tab[:,0],tab[:,1])
        fe=np.array([np.interp(t,tab[:,0],En[:,i])/xe for i in range(p)])
        fo=np.array([np.interp(t,tab[:,0],On[:,i])/xe for i in range(p)])
        ym=v[:,[0]]+ev*se
        cy=collision_action(c,t,ym);co=collision_action(c,t,ov)
        b[:,1:1+p]+=fe*cy+(so*so/se)*fo*co
        b[:,1+p:]+=se*fe*co+fo*cy
        return b.ravel()
    sol=solve_ivp(rhs,(0.,tab[-1,0]),z.ravel(),method="DOP853",rtol=rtol,atol=rtol/100,max_step=max_step)
    if not sol.success or not np.isfinite(sol.y).all():raise RuntimeError(sol.message)
    end=sol.y[:,-1].reshape(n,1+2*p)
    return {"base":end[:,0],"even":end[:,1:1+p]*se,"odd":end[:,1+p:]*so,"scaled_even":end[:,1:1+p],"scaled_odd":end[:,1+p:],
            "even_scale":se,"odd_scale":so,"nfev":int(sol.nfev),"max_endpoint_constraint":float(np.max(abs(s["constraint"](tab[-1,0],end))))}
