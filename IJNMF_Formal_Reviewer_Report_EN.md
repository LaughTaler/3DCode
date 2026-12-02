# Reviewer Report

**Manuscript title:** Boundary-constrained multiresolution HashGrid neural fields for anisotropic boundary-layer mesh generation

**Recommendation:** Major Revision

## General assessment

The manuscript presents a framework for three-dimensional anisotropic boundary-layer mesh generation that combines geometric guidance, a multiresolution HashGrid representation, and a learned residual direction field. The topic is relevant to mesh generation for near-wall flow simulation, and the combination of geometric guidance with a compact neural representation is of interest. The reported mesh-quality comparisons and aerodynamic convergence histories provide a basis for assessing the proposed approach.

Several issues nevertheless require clarification before the manuscript can be considered for publication. The flow-validation case and comparison conditions are not sufficiently documented, the coordinate transformations and boundary supervision require more precise definitions, and the descriptions of residual regularization and the final advancing direction are not consistently distinguished. The inconsistency in Table 4 also requires verification against the original data. I therefore recommend major revision. The comments below focus on the documentation and interpretation of the numerical results, consistency of the mathematical description, and correction of the reported statistics.

## Major comments

### 1. Provide details of the flow-validation case and numerical setup

Section 4.2.4 mainly presents the iteration histories of the lift and drag coefficients, while the description of the validation case and numerical conditions remains insufficient. Please specify the geometry and its physical dimensions, reference length, full-model or half-model configuration, Reynolds number, Mach number or freestream velocity, angle of attack, and fluid properties. The governing equations, turbulence model and near-wall treatment, steady or unsteady formulation, computational domain, and boundary conditions should also be provided. In addition, please report the Fluent version, solver type, pressure-velocity coupling method, and spatial discretization schemes.

A table should summarize the total number of cells in the complete fluid domain, surface element count, boundary-layer prism cell count, physical first-layer thickness, number of layers, growth ratio, and total boundary-layer thickness for both the proposed mesh and the Pointwise reference mesh. Please clarify whether the two simulations use the same physical models and solver settings. The reference area, density, velocity, force directions, and wall surfaces used to calculate the lift and drag coefficients should also be specified and kept consistent between the two cases, so that the comparison conditions are clear and reproducible.

### 2. Quantify the final aerodynamic coefficients and differences between the two meshes

The lift and drag histories in Fig. 9 indicate that the iterative solutions approach stable values. However, similarity in the curve shapes alone is insufficient to quantify agreement between the aerodynamic results obtained on the two meshes. In addition to retaining the convergence histories, please provide a table of the final lift and drag coefficients, including the absolute differences and, where appropriate, relative differences between the proposed mesh and the Pointwise reference mesh. When a reference coefficient is close to zero, absolute differences should be emphasized to avoid misleading relative differences.

If averages over the final iterations are used, please specify the averaging interval and the associated fluctuations. Reporting the pressure and viscous contributions to drag would also help determine whether agreement in total drag is accompanied by differences in its components. Please state the convergence criteria and use the available residual and mass-conservation records to support the stability of the results. The conclusions should remain consistent with the evidence: agreement between the two meshes should be described as numerical agreement under the specified conditions, rather than being used alone to establish physical predictive accuracy.

### 3. Distinguish global geometry normalization from the internal HashGrid coordinate mapping

The current description of coordinate normalization does not clearly distinguish the global normalization performed during geometry preprocessing from the coordinate mapping used internally by the HashGrid encoder. Please define these two operations separately, clarify whether the inner and outer boundaries use the same translation and scale, and identify the coordinate space in which geometric distances, sampling offsets, and finite-difference steps are evaluated.

Please also provide the conversion between normalized lengths and lengths in the original input coordinates, and clarify whether the encoder coordinate mapping is used only for feature lookup. This would prevent confusion between axis-wise scaling in the encoding space and the metric used for geometric distances. The notation and terminology should be consistent across Sections 3.1–3.2 and 3.4.

### 4. Define the outer-boundary supervision directions and their interpolation

The definition of the outer-boundary supervision vectors is ambiguous. It is unclear whether these vectors are geometric normals of the outer surface or reference extrusion directions determined by the lines connecting corresponding inner and outer vertices. Please explain how the vectors are constructed, identify the required vertex correspondence, and provide a mathematical definition.

For samples on an outer-boundary triangle, please describe how the vertex directions are interpolated and normalized, together with the conditions under which this direction definition applies. The boundary-extraction description in Section 3.1 and the target vectors in the outer-boundary loss in Section 3.5 should use consistent notation and terminology, clearly distinguishing reference extrusion directions from geometric outer-surface normals.

### 5. Make the regularized field and loss definition consistent, and clarify the scope of quintic interpolation

Sections 3.4–3.5, Fig. 3, and Eq. (12) are inconsistent in their descriptions of the quantity being regularized. Equation (12) constrains the network residual field $\Phi$, whereas the advancing procedure uses the normalized direction obtained after combining the geometric prior with the distance-modulated residual. Please distinguish these quantities explicitly, consistently identify the field to which the Laplacian penalty is applied, and align the computational paths and total-loss expression in Fig. 3 with the main text. In addition, please specify the summation or averaging convention over samples and output components in Eq. (12), so that the loss definition is consistent with the reported weight.

The continuity discussion for quintic interpolation should be limited to the HashGrid encoding and the associated residual representation, rather than being extended directly to a global smoothness guarantee for the final advancing direction field. Changes in the set of nearby triangles may affect the continuity of the geometric guidance and fused distance, while normalization may amplify local directional variation when the composite vector has a small norm. Please state these conditions and limitations, and revise the corresponding claims in the methodology, ablation discussion, and conclusions accordingly.

### 6. Verify the bin counts, percentages, and evaluated cell population in Table 4

In Table 4, the MLP orthogonal-quality bin counts sum to 2,130,850, whereas its skewness bin counts sum to 2,131,534. The final skewness bin, which lists 29,684 cells and 1.36%, also requires verification. If the two metrics are evaluated on the same set of mesh cells, their total counts should agree.

Please check the original data to determine whether the discrepancy arises from an incorrectly recorded count, a percentage calculation, or a difference in the evaluated cell population, and ensure that the counts, percentages, and total cell numbers are mutually consistent. The table note should identify the evaluated cells, the total cell count for each method, the bin-endpoint convention, and the number of decimal places used for percentages, enabling readers to verify and compare the results.

## Minor comment

### 7. Correct punctuation and bibliographic formatting in the references

Some references contain punctuation errors or incomplete bibliographic information. For example, the title of Reference 1 on page 19 ends with “Science?.”, with a redundant period after the question mark. References 15 and 16 include the form “In: .”, indicating that the relevant conference information is not displayed completely. Please check the bibliographic database entries and the typeset reference list, remove duplicated or isolated punctuation, supply the necessary conference and publication information, and apply a consistent reference format throughout.
