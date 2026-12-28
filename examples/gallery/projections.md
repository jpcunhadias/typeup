---
course: Linear algebra
label: Geometry
date: '2026-01-21'
---

# Orthogonal projection

How close can a point get to a line? Take a vector $\mathbf{v}$ and
a line through the origin with direction $\mathbf{u}\ne\mathbf{0}$.
We want the point on the line nearest to $\mathbf{v}$.

## Choose a point on the line {.step}

::: question
**Check**
Why just one scalar?
:::

Every point on the line is a multiple of the same direction vector.
Write the candidate as $\mathbf{p}=t\mathbf{u}$. Choosing a point
amounts to choosing the real number $t$.

::: {.definition title="Residual"}
The residual $\mathbf{r}=\mathbf{v}-\mathbf{p}$ is the vector from
the candidate point to the original point.
:::

## Make the residual perpendicular {.step}

::: aside
**Geometry**
Think of the shortest path to a straight road.
:::

At the closest point, the residual makes a right angle with the
line. Its dot product with the direction vector must vanish.

$$
0=(\mathbf{v}-t\mathbf{u})\cdot\mathbf{u}
  =\mathbf{v}\cdot\mathbf{u}-t(\mathbf{u}\cdot\mathbf{u}).
$$

::: {.theorem title="Projection onto a line"}
The closest point on the line is

$$
\mathbf{p}=\frac{\mathbf{v}\cdot\mathbf{u}}
{\mathbf{u}\cdot\mathbf{u}}\,\mathbf{u}.
$$
:::

## Check the result {.step}

::: question
**Try it**
What if the direction is reversed?
:::

With $\mathbf{v}=(4,2)$ and $\mathbf{u}=(1,1)$, the scalar is
$6/2=3$. The closest point is $(3,3)$. The residual $(1,-1)$
has zero dot product with $(1,1)$.

> **[Added]** Reversing the direction changes the sign of the scalar.
> The point on the line stays the same.
