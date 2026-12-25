# Proof omitted from the paper for space

Lemma (window hazard). Section 5.4 of the paper states the result and refers here. LaTeX source, as in the paper before December 23, 2026:

```latex
\begin{lemma}\label{lem:window}
Let $S$ be positive and differentiable with hazard $h$, and let $p>0$. If $h$ is
nonincreasing, so is $h_p$.
\end{lemma}

\begin{proof}
Write $N(a)=S(a)-S(a+p)$ and $M(a)=G(a+p)-G(a)$, so $h_p=N/M$, and let
$f=hS$ be the density. Then $N'=f(a+p)-f(a)$ and $M'=-N$, so
$h_p'=\bigl((f(a+p)-f(a))M+N^2\bigr)/M^2$, which is nonpositive if and only
if $h_p N\le h(a)S(a)-h(a+p)S(a+p)$. Because
$h_p=M^{-1}\int_a^{a+p}h(u)S(u)\,du$ is a weighted average of $h$ over $[a,a+p]$ and
$h$ is nonincreasing, $h(a+p)\le h_p(a)\le h(a)$. Hence
$h_pS(a)\le h(a)S(a)$ and $-h_pS(a+p)\le -h(a+p)S(a+p)$, and their sum is the required inequality.
\end{proof}
```
