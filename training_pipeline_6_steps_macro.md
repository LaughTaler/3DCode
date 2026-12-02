# Learning-Guided 3D Boundary-Layer Mesh Generation Pipeline

This document summarizes the overall workflow at a high level. It is intended as a concise basis for a publication-quality pipeline figure in a CAD / geometric modeling context.

---

## Overview

The proposed workflow learns a continuous volumetric growth-direction field from an existing prism-layer mesh, then uses the learned field to guide advancing-front generation of a multi-layer boundary-layer mesh.

Rather than directly predicting mesh elements, the method first extracts geometric supervision from the original mesh, trains a neural direction field in the normalized computational domain, and finally queries this field during layer-by-layer mesh advancement.

---

## Stage 1: Boundary Decomposition

The initial prism-layer mesh is decomposed into an inner boundary and an outer boundary.  
The inner boundary represents the wall surface, while the outer boundary provides a reference for the desired outward growth behavior.

This stage converts the original volumetric mesh into geometric supervision for learning a boundary-layer growth field.

---

## Stage 2: Geometry Normalization

The extracted geometry is transformed into a normalized coordinate system.  
This provides a stable spatial domain for neural field learning while preserving the relative arrangement between the wall surface and the outer boundary.

Surface normals on the wall boundary are also prepared as local geometric guidance for near-wall growth.

---

## Stage 3: Training Sample Construction

Training samples are assembled from the wall boundary, the outer boundary, and the volume between them.  
Boundary samples constrain the direction field near the two geometric limits, while interior samples regularize the field throughout the boundary-layer region.

This stage transforms the geometric mesh information into a learnable continuous field representation problem.

---

## Stage 4: Neural Direction Field Initialization

A neural field model is initialized to represent the spatially varying growth direction.  
In the current implementation, a multi-resolution hash-grid representation is used to capture both global trends and local geometric variations.

The model maps a spatial position to a three-dimensional growth direction.

---

## Stage 5: Direction Field Training

The neural field is trained using boundary-direction constraints and field smoothness regularization.  
The wall boundary encourages physically meaningful near-wall growth, the outer boundary provides global guidance, and the volumetric regularization promotes a smooth and coherent direction field.

After training, the model represents a continuous growth-direction field over the boundary-layer domain.

---

## Stage 6: Advancing-Front Mesh Generation

The trained direction field is queried during an advancing-front procedure.  
Starting from the wall surface, the current front is repeatedly displaced along the predicted growth directions to form successive prism layers.

This produces a multi-layer boundary-layer mesh guided by the learned geometric field.

---

## Figure Structure

The pipeline can be illustrated as a six-stage left-to-right workflow:

```text
Initial prism-layer mesh
    -> Boundary decomposition
    -> Geometry normalization
    -> Training sample construction
    -> Neural direction field initialization
    -> Direction field training
    -> Advancing-front mesh generation
    -> Multi-layer boundary-layer mesh
```

---

## Mermaid Draft

```mermaid
flowchart LR
    A["Initial Prism-Layer Mesh"] --> B["Boundary Decomposition"]
    B --> C["Geometry Normalization"]
    C --> D["Training Sample Construction"]
    D --> E["Neural Direction Field"]
    E --> F["Field Training"]
    F --> G["Advancing-Front Generation"]
    G --> H["Multi-Layer Boundary-Layer Mesh"]
```

---

## Image Generation Prompt Draft

```text
Create a publication-quality technical pipeline diagram for a CAD and geometric modeling paper.

The diagram should show a six-stage workflow for learning-guided 3D boundary-layer mesh generation:
1. Initial prism-layer mesh.
2. Boundary decomposition into wall boundary and outer reference boundary.
3. Geometry normalization into a stable computational domain.
4. Training sample construction from boundary and volumetric regions.
5. Neural direction field learning using a multi-resolution representation.
6. Advancing-front generation of a multi-layer prism boundary-layer mesh.

Use a clean academic style, white background, subtle blue-gray color palette, thin arrows, concise labels, and minimal visual clutter.
Represent the neural field as a smooth volumetric vector field and the final output as layered prism elements growing from a curved 3D surface.
Avoid implementation details, code variables, parameter names, or software-specific notation.
```

---

## Core Message

The method learns a continuous geometric growth-direction field from an existing prism-layer mesh and uses this field to guide robust multi-layer boundary-layer mesh generation.
