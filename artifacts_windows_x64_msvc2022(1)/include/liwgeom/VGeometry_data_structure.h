#pragma once
#include <liwgeom/geometry_data_struct.h>
#include <array>
#include <functional>
#include <vector>

namespace TiGER {

   struct VGeometryCurve : public GeometryCurve {
    public:
      VGeometryCurve() = default;
      virtual ~VGeometryCurve() = default;
      std::vector<std::shared_ptr<TiGER::GeometryCurve>> subCurvesSet;
      int v_tag = 0;
      double offset = 0.0;
      int originalCurveId = -1;
      std::shared_ptr<TiGER::GeometryCurve> supportCurve;
      // std::vector<vec3d> points;

    public:
      double uFirst = 0.0;
      double uLast = 0.0;
   };

   struct VGeometrySurface : public GeometrySurface {
    public:
      VGeometrySurface() = default;
      virtual ~VGeometrySurface() = default;
      std::shared_ptr<TiGER::GeometrySurface> supportSurface;
      std::array<double, 4> scope;
   };

} // namespace TiGER
