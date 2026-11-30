# Probability-valued diagramm and stochastic connections for HTT

Date: 2026-11-30. Task owner: `/root/htt_identifiability`, second bounded construction packet. This extends the SAME htt_base R1–R10 theory loop after the user's explicit request to actively use distributions and related quantities as diagramm/connection objects. No repository changes or new loop are performed.

## L1. The statistical objects

A context `c` specifies a physical carrier space `E_c` together with frame, congruence, epoch/depth, normalization, sky support, selection, source law, calibration and missing-domain conventions. The carrier retains the sample-by-functional tensor indices, signs, parity and any history needed by the selected functional. Finite-dimensional tensor arrays with declared constraints are standard Borel spaces; all general measure-theoretic results below assume standard Borel spaces and measurable maps. Exact examples use finite alphabets.

A probability-valued diagram assigns a law

\[
c\longmapsto P_c\in\mathcal P(E_c)
\]

and a stochastic connection along a declared arrow assigns a Markov kernel

\[
K_{cd}:E_c\rightsquigarrow E_d,
\qquad P_d=P_cK_{cd},\qquad
(P_cK_{cd})(A)=\int K_{cd}(z,A)P_c(dz). \tag{L1}
\]

The equality in (L1) is a testable law-consistency requirement, not a definition that manufactures a missing physical law. A coupling `J_cd` with marginals `P_c,P_d` supplies such a kernel by disintegration,

\[
J_{cd}(dz,dw)=P_c(dz)K_{cd}(z,dw). \tag{L2}
\]

Marginals do not determine `J_cd`. The conditional kernel is defined only `P_c`-almost surely. Its version can be reused for a new law absolutely continuous with respect to `P_c`; off the old support, a learned conditional is extra information rather than a consequence of disintegration.

A deterministic physical map `T_cd` is the special connection `K_cd(z,.)=delta_{T_cd(z)}`. A retrodictive conditional, an information-discarding map, a frame change and a physical depth transport have different scientific meanings even when all admit kernel notation. A depth coordinate is not automatically physical time, and a stochastic connection is not automatically a causal dynamics or an invertible geometric connection.

For the original FRG occurrence/region construction, the new statistical objects enrich the region labels by laws and conditional relations. If two occurrences have the same typed region label, a single law-valued connection on labels exists only when their assigned laws agree; otherwise the label must retain the source/context information that distinguishes them. This is the original fiber-constancy descent criterion applied to a probability-valued target, not a replacement of all overlapping diagrams by partitions.

### L1a. Observable-side description and the point-free distinction

The dual connection acts on bounded measurable observables by

\[
(T_{cd}f)(z)=\int f(w)K_{cd}(z,dw).
\]

It is linear, positive, unital and preserves bounded monotone limits. Expectations obey

\[
E_{P_d}f=E_{P_c}(T_{cd}f),\qquad
T_{ce}=T_{cd}T_{de}
\]

when the kernels compose. Conversely, a positive linear unital operator on bounded measurable functions that preserves bounded increasing limits defines a kernel by `K(z,A)=T 1_A(z)`: positivity gives nonnegative masses, linearity gives finite additivity, unitality gives unit total mass, and monotone continuity gives countable additivity. Pointwise measurable outputs give the kernel's measurability. In a finite state space, linearity, positivity and unitality are exactly the row-stochastic matrix conditions.

This description starts from events/observables and their expectations instead of from a distinguished point. It is related to point-free thinking but includes numerical probability weights, conditional dependence and countable-additivity structure. A sigma algebra of measurable events is not automatically the frame of opens of a locale. Nor is a general stochastic pullback an algebra or Boolean homomorphism: for a fair binary output, `T(1_A^2)=1/2` but `(T1_A)^2=1/4`. Deterministic pullbacks have the stronger product-preserving property. These distinctions specify what the extra probabilistic connection contributes.

Fritz's Markov-category formulation is a primary comparator for kernels, conditioning and categorical probability; this note supplies the specific HTT construction and finite proofs rather than claiming novelty of the general framework.[LIT1]

## L2. Five-view readout of one diagram

Fix the analysis contract `alpha`: physical anchor, source/null law identity, thresholds, floor, estimator, frame and transport. On a common admitted path carrier `Z`, the marked readout can contain per-draw tensor `x`, the applicable `q`, admitted `f` and path `g`:

\[
\Phi_\alpha:Z\longrightarrow\mathcal X\times\mathcal Q\times\mathcal F\times\mathcal G.
\]

Its joint distribution is the SINGLE pushforward `Phi_alpha# P`. The exceedance surface is a law functional,

\[
\Pi_{P,\alpha}(t)=P\{T_\alpha(Z)>t\}, \tag{L3}
\]

with the current P1 strict `>` convention. It is not automatically a fifth independent random coordinate. If a fixed reference law supplies a pointwise tail transform, that transform may be added to `Phi_alpha`; its reference identity remains part of `alpha`. A product of five marginal likelihoods is not introduced.

Current pinned source `htt/obsstat/publication_functionals.py` at commit `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`, blob `ba20b4d9707de94011fc9e3f8e3d18f93905e5d7`, was directly read in the preserved excerpts. It supplies the signed `Q_sigma`, sign-clean sector utilization, strict partial exceedance and the depth contrast

\[
\log G_F=\log\max(F_{\rm cmp},\delta)-\log\max(F_{\rm ref},\delta),\qquad0<\delta\le1, \tag{L4}
\]

with common congruence, normalization, sky support, selection and covariance contracts. Thus the relevant depth diagram contains a coupling of the two `F` instances, not just their separate marginal laws. General body-typed gauges and physical occupancy variants retain their separate declared domains.

Partial domains can be encoded as marked outcomes `E_c disjoint-union {bottom_unmeasured,bottom_domain}` with their original masses. This is bookkeeping of known/unknown status, not an assignment of physical values to the markers. The kernel of a marker into another context is unspecified unless actual evidence supplies it; declaring all missing markers absorbing would add a scientific assumption. Conditioning on the defined subset and renormalizing changes the source law and discards the missing mass. The common-law completion set should instead preserve all draw IDs, weights and separator marginals, including typed status where shared.

The diagram can carry a set of compatible laws or kernels when an input is missing. The parent's common-completion linear program supplies extrema over ONE such compatible family. A working Gaussian/source-summary law remains a working law after gluing; the construction does not turn it into a physical posterior.

## L3. Constructive gluing on a tree

Let `T=(V,E)` be a finite tree of standard Borel variables `X_i`. Suppose each edge has a joint law `P_ij` and that all its vertex marginals agree with prescribed `P_i`. Choose a root `r`, orient edges away from it, and disintegrate each edge as

\[
P_{ij}(dx_i,dx_j)=P_i(dx_i)K_{j|i}(x_i,dx_j).
\]

Then the iterated kernel product

\[
\boxed{P_T(dx_V)=P_r(dx_r)\prod_{i\to j}K_{j|i}(x_i,dx_j)} \tag{L5}
\]

is a joint law with every prescribed edge marginal. It is the unique extension in the following explicitly specified local-Markov class: in a parent-first ordering, the conditional law of each nonroot variable given all previously introduced variables is `K_{j|parent(j)}(X_parent,.)`, almost surely. Equivalently, for every oriented edge, the whole child subtree is conditionally independent of the remaining variables given its separating parent. Independence only between different child subtrees at a vertex is insufficient, since it is vacuous along a chain with one child at each vertex.

**Proof.** Order vertices so parents precede children. At each step attach one normalized kernel; repeated integration shows total mass one. Induction gives the parent's marginal `P_i`; adjoining its child gives `P_i K_{j|i}=P_ij`. Integrating all descendants removes normalized kernels, so earlier marginals remain unchanged. In the stated conditional-independent class, repeated conditional factorization forces exactly (L5), proving uniqueness there. Kernel versions on `P_i`-null sets do not change the resulting law. Other joint laws with the same edge marginals can exist if conditional independence is not imposed.

For finite alphabets, on the supported configurations this is

\[
p_T(x_V)=\frac{\prod_{ij\in E}p_{ij}(x_i,x_j)}
{\prod_{i\in V}p_i(x_i)^{\deg(i)-1}}. \tag{L6}
\]

The kernel construction defines zero-marginal cases without `0/0`; the displayed quotient is not used there. The one-vertex case is simply `P_r`.

### Junction-tree version

Let the nodes of a tree be cliques `C_a` of a finite variable family. Require the running-intersection property: all cliques containing any one variable form a connected subtree. Give clique laws `P_Ca` whose marginals agree on each separator `S_ab=C_a intersect C_b`.

Starting at a root clique, attach the law of each new block `C_b minus S_ab` conditionally on `S_ab`, using the child's clique law. Running intersection guarantees that the overlap with all previously attached variables is contained in that separator, so no new step overwrites a different already-declared coordinate. The same normalized-kernel proof yields a common joint extension. Uniqueness is restricted to laws whose conditional distribution of each new block given all previous variables equals this separator-conditioned kernel, equivalently whose two sides of each tree edge are conditionally independent given the separator. For finite alphabets,

\[
p_T(x)=\frac{\prod_a p_{C_a}(x_{C_a})}
{\prod_{ab\in E(T)}p_{S_{ab}}(x_{S_{ab}})} \tag{L7}
\]

on supported configurations. Adding triangulation edges to a cyclic diagram does not supply the larger clique laws needed by this construction; those remain extra input.

Dependence-tree probability models and their information approximation are established; Chow–Liu's original paper is a primary comparator.[LIT2] The present use is a typed HTT law-completion method conditional on actual separator laws and explicit conditional-independence assumptions.

## L4. The information cost of choosing a Markov section

Take any joint law `P_012`. Let its adjacent pair laws be `P_01,P_12`, with common `P_1`, and construct their conditional-independent extension

\[
Q_{012}=P_1(dx_1)P(dx_0|x_1)P(dx_2|x_1). \tag{L8}
\]

Then

\[
\boxed{D(P_{012}\|Q_{012})=I_P(X_0;X_2\mid X_1).} \tag{L9}
\]

This is an equality in extended nonnegative reals, with natural logarithms. In finite alphabets, insert `q=p_01 p_12/p_1` into `sum p log(p/q)`; the result is
`H(P_01)+H(P_12)-H(P_1)-H(P_012)`, exactly conditional mutual information. For standard Borel variables, disintegrate both measures over `X_1` and apply the conditional relative-entropy chain rule: the integrand is the divergence of `P_02|1` from the product `P_0|1 P_2|1`. A singular conditional law can make both sides infinite; finite information is an additional condition for useful quantitative bounds.

For any fixed measurable HTT readout `Phi_alpha`, deterministic data processing and Pinsker imply

\[
\operatorname{TV}(\Phi_{\alpha\#}P,\Phi_{\alpha\#}Q)
\le\operatorname{TV}(P,Q)
\le\sqrt{\frac{I_P(X_0;X_2|X_1)}2}. \tag{L10}
\]

Consequently a fixed strict exceedance probability differs by at most this bound; for bounded scalar `h`, the expectation difference is at most `osc(h)` times the bound. For vector/tensor components one applies the inequality to the actual dual test function with its units. Unbounded raw tensor moments need additional moment/tail assumptions. Fitting a new anchor, null, threshold, estimator or transport between `P` and `Q` changes `Phi_alpha`; (L10) alone does not cover that extra change.

For (L4), `F in [0,1]` and a fixed positive floor give
`log G_F in [log delta,-log delta]`. Thus the bounded-log-contrast expectation error is at most `2 log(1/delta) TV(P,Q)`. The tail event `G_F>g` has the simpler coefficient one. This explicitly connects the connection approximation to HTT outputs.

For a full chain `X_0,...,X_n`, the first-order Markov section built from its actual adjacent laws is

\[
Q=P_0\prod_{j=1}^n P(dX_j\mid X_{j-1}),
\]

and conditional factorization gives

\[
\boxed{D(P\|Q)=\sum_{j=2}^n I_P(X_j;X_0,\ldots,X_{j-2}\mid X_{j-1}).} \tag{L11}
\]

An order-`h` section retains the initial `h`-block and conditionals given the previous `h` variables; the lost information is the corresponding sum of conditional mutual informations with the older past, given that block. Therefore an adequate connection state may need a path/history carrier instead of one depth slice. This turns the DAD memory question into a concrete statistical criterion. Its information terms require actual joint data or proved bounds; they are not estimated from the adjacent marginals alone.

For finite alphabets, the tree extension also maximizes Shannon entropy among extensions of its prescribed edge laws. Indeed, the expectation of `log q_T` is fixed by those edge and vertex marginals, so `D(P||P_T)=H(P_T)-H(P)`. Equality holds only at `P=P_T`. This is a completion rule, not evidence that nature selected it. In general continuous settings a coordinate-independent maximum-entropy assertion needs a declared reference measure; D6's reference-dependent relative-entropy section provides the appropriate alternative.

## L5. A cycle obstruction with a sharp repair distance

Let `X_0,X_1,X_2` be binary. Give each pair the law

\[
J=\begin{pmatrix}0&1/2\\1/2&0\end{pmatrix}.
\]

All single-variable separator marginals are uniform, so the pair laws are pairwise consistent. They have no common joint extension. For every binary triple,

\[
W=1_{X_0\ne X_1}+1_{X_1\ne X_2}+1_{X_2\ne X_0}\le2, \tag{L12}
\]

whereas the three proposed pair laws demand `E W=3`. Equivalently, the first two perfect anticorrelations force equality of `X_0` and `X_2`, contradicting the third.

If a candidate common law has edge marginals `J_e'`, put `epsilon_e=TV(J_e',J)`. Since an event probability changes by at most TV,

\[
\sum_e\epsilon_e\ge1,
\qquad \max_e\epsilon_e\ge1/3. \tag{L13}
\]

This is sharp: the uniform distribution on the six nonconstant binary triples has each pair law

\[
J'=\begin{pmatrix}1/6&1/3\\1/3&1/6\end{pmatrix},
\qquad TV(J',J)=1/3.
\]

Thus exact agreement of overlapping one-variable summaries does not suffice for a common law on a cycle; a quantitative error budget below (L13) cannot repair this particular diagram. This is a classical finite marginal-compatibility obstruction, not a quantum-contextuality claim or a new universal no-go theorem. Vorob'ev's original marginal-extension problem is the primary historical comparator.[LIT3]

## L6. Explicit HTT depth-law family

Let an admitted, same-contract `F` take values `a=1/4`, `b=3/4` with uniform marginal at each of two depths, and let

\[
J_t=\begin{pmatrix}t&1/2-t\\1/2-t&t\end{pmatrix},\qquad0\le t\le1/2. \tag{L14}
\]

Choose the predeclared floor `0<delta<1/4`, so it is inactive on this example. Then `G_F=F_1/F_0` and

\[
P(G_F=1)=2t,\quad P(G_F=3)=P(G_F=1/3)=1/2-t,
\]
\[
\boxed{P(G_F>1)=1/2-t,\quad E\log G_F=0,\quad
\operatorname{Var}(\log G_F)=(1-2t)(\log3)^2,}
\tag{L15}
\]
\[
\operatorname{Cov}(F_0,F_1)=t/4-1/16. \tag{L16}
\]

The stochastic connection is

\[
K_t=2J_t=\begin{pmatrix}2t&1-2t\\1-2t&2t\end{pmatrix}.
\]

Its eigenvalues are `1` and `r=4t-1`. The uniform law is invariant. Compositions obey

\[
K_{t_1}K_{t_2}=K_{t_*},\qquad
t_*=[1+(4t_1-1)(4t_2-1)]/4. \tag{L17}
\]

For a homogeneous Markov section across `n` transitions, the endpoint correlation parameter is `r^n`; hence
`P(G_F(endpoint)>1)=(1-r^n)/4` and
`Var(log G_F(endpoint))=(1-r^n)(log 3)^2/2`.
These predictions use the Markov-section assumption. The parameter `t` is a coupling input to constrain or infer from actual paired depths; one cannot infer it from the two uniform marginals. In particular all marginals and all mean log contrasts in (L15) agree across the family, while the tail and variance differ.

Even knowing two adjacent pair laws is insufficient for a three-depth path. Let `X_0,X_1` be independent fair bits and set `X_2=X_0`; map bits to the two `F` values. Both adjacent pairs are independent (`t=1/4`), exactly as in the independent Markov section. The true endpoint contrast is identically one, while the Markov section gives `P(G_F(endpoint)>1)=1/4`. Here `D(P||Q)=I(X_0;X_2|X_1)=log 2`. This finite example detects hidden path memory which a one-step connection discards.

## L7. Connection errors and their output-specific propagation

Let two sets of kernels `K_j,L_j` act on the same chain of spaces with the same initial law `mu_0`. For a bounded terminal observable `f`, direct telescoping gives

\[
\mu_0K_1\cdots K_nf-\mu_0L_1\cdots L_nf
=\sum_{j=1}^n\mu_0K_1\cdots K_{j-1}(K_j-L_j)L_{j+1}\cdots L_nf. \tag{L18}
\]

This order is important for noncommuting kernels. Define

\[
e_j=\int TV(K_j(x,.),L_j(x,.))\,(\mu_0K_1\cdots K_{j-1})(dx),
\quad
\tau(L)=\sup_{x,x'}TV(L(x,.),L(x',.)).
\]

For zero-mass signed differences, `|integral g d(P-Q)|<=osc(g)TV(P,Q)`. Also `osc(Lg)<=tau(L)osc(g)`. Apply these two elementary inequalities to each term in (L18):

\[
\boxed{|E_K f-E_L f|\le\operatorname{osc}(f)
\sum_{j=1}^n e_j\prod_{k=j+1}^n\tau(L_k).} \tag{L19}
\]

If the target is a history functional such as `G_F`, augment the state by the required history. The same proof holds, but the augmented kernel often has `tau=1` because distinct pasts remain distinguishable. A small terminal-state contraction must not be used as a bound on a path event without this step. The always-valid path bound is `|E_K h-E_L h|<=osc(h) sum_j e_j`, with the actual prefix laws in `e_j`.

For competing paths between the same contexts, comparing their composed kernels on the required tensor/event test class gives a connection-path defect. Equality after averaging under one `P_c` is weaker than equality of the kernels on all states. A direct long-depth conditional and a composition of adjacent conditionals can disagree precisely because the retained separator forgot history, as (L9) and (L11) quantify. A geometric holonomy interpretation would require additional structure beyond the stochastic composition used here.

## L8. Concrete methodology to hand off

1. Specify contexts using full physical and source contracts. Store tensor/path carriers rather than replacing them by marginal scalar summaries.
2. Record clique or paired-depth laws, shared IDs/weights, separator projections and domain markers. Compare separator marginals before attempting a common-law construction.
3. On a tree or declared junction tree, construct the conditional product (L5)/(L7). Tag it as an admitted physical CI model, a working Markov completion, or a reference-dependent completion according to the actual evidence.
4. On cycles, test the marginal constraints jointly. Preserve an explicit incompatibility witness such as (L12), or retain the feasible completion family for output bounds. Do not separately maximize each edge or threshold using inconsistent completions.
5. Push the common law or completion family through the SAME typed HTT readout. Report fixed-threshold strict tails, tensor-valued means only with integrability, and complete depth/path dependence. Keep partial mass in place.
6. Assess any memory compression by (L9)/(L11), and any connection approximation by (L19). If the needed information is unavailable, retain coupling sensitivity or completion intervals, as (L15) concretely demonstrates.

These steps are a statistical-method development, not a second implementation loop. Current code offers `DepthContract`, partial draws and explicit floor/strict-tail semantics; a future integration can add adjacent law-diagram and compatibility modules without redefining those quantities. No physical posterior or Bianchi-family identification is produced in this theory task.

## Literature and evidence

[LIT1] Tobias Fritz, *A synthetic approach to Markov kernels, conditional independence and theorems on sufficient statistics*, Advances in Mathematics 370 (2020), arXiv:1908.07021v8. Primary full text opened: https://arxiv.org/html/1908.07021v8 . §§2,4,7,11–14 identify the categorical comparator. Retrieved source `turn262695290view0`; parent must reopen before citing in its own web-citation format.

[LIT2] C. K. Chow and C. N. Liu, *Approximating Discrete Probability Distributions with Dependence Trees*, IEEE Transactions on Information Theory 14(3) (1968), 462–467, DOI10.1109/TIT.1968.1054142. Original PDF opened and §§II–III read: https://cs.nyu.edu/home/people/in_memoriam/roweis/csc2515-2006/readings/chowliu.pdf . Retrieved source `turn262695290view1`.

[LIT3] N. N. Vorob'ev, *Consistent Families of Measures and Their Extensions*, Theory of Probability and its Applications 7(2) (1962), 147–163, DOI10.1137/1107014. Journal/Steklov primary record and stated extension theorem read: https://www.mathnet.ru/php/archive.phtml?jrnid=tvp&option_lang=eng&paperid=4710&wshow=paper . Retrieved source `turn262695290view2`. This record, rather than a claimed full-paper translation, was inspected. The binary obstruction above has its own complete elementary proof.

Exact script `law_diagrams_exact.py` checks specified finite gluing examples, the conditional-information identity, the sharp cycle repair, the two-depth HTT law family, noncommuting telescoping and the difference between endpoint and path observables. The universal statements rely on their written proofs and stated hypotheses. No novelty claim for general Markov, marginal-extension or information inequalities is made.
