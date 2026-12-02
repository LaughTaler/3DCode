#pragma once

#include "common/mesh_data_struct.h"

namespace TiGER {
namespace discrete_geometry_tool {

Tiger_API bool surfaceIntersection(const SurfaceMesh &inputSurf1,
                                   const SurfaceMesh &inputSurf2,
                                   SurfaceMesh &outputSurf1,
                                   SurfaceMesh &outputSurf2,
                                   std::vector<std::array<int, 2>> &intersectEdges);

} // namespace discrete_geometry_tool
} // namespace TiGER
