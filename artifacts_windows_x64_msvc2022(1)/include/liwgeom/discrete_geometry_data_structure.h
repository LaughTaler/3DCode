#pragma once
#include "geometry_data_struct.h"
#include <common/mesh_data_struct.h>

#ifdef DIM
#undef DIM
#endif

namespace TiGER {

   struct DiscreteGeometryParaCurve : public GeometryCurve {
    public:
      DiscreteGeometryParaCurve() = default;
      std::function<bool()> parameterizeFunction;
      std::function<bool()> updateParameterizeFunction;
      virtual ~DiscreteGeometryParaCurve() = default;

    public:
      TiGER::LineMesh _linemesh;
   };

   struct DiscreteGeometryParaSurface : public GeometrySurface {
    public:
      DiscreteGeometryParaSurface() = default;
      std::function<bool()> parameterizeFunction;
      std::function<bool()> updateParameterizeFunction;
      DiscreteGeometryParaSurface &operator=(DiscreteGeometryParaSurface &&) noexcept = default;
      virtual ~DiscreteGeometryParaSurface() = default;

    public:
      TiGER::SurfaceMesh _surfacemesh;
      Eigen::MatrixXd coord_map;
      Eigen::MatrixXd uv_map;
      Eigen::MatrixXi F;
      std::shared_ptr<void> aabb_cache_d0;
      bool normal_cache_valid = false;
      int cached_aabb_nVerts = 0;
      int cached_aabb_nTris = 0;
   };

   Tiger_API void initDiscreteGeometryParaCurve(TiGER::DiscreteGeometryParaCurve &c, const TiGER::LineMesh &mesh);
   Tiger_API void initDiscreteGeometryParaSurface(TiGER::DiscreteGeometryParaSurface &s, const TiGER::SurfaceMesh &smesh);

} // namespace TiGER
