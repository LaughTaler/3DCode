#ifndef _TIGER_POLY_MESH_CVT_H_
#define _TIGER_POLY_MESH_CVT_H_

#include "core/PolyMesh_cvt.h"
#include "poly_mesh_cvt/poly_mesh_cvt_parameters.h"
#include "common/definitions.h"
#include "common/mesh_data_struct.h"
#include "liwgeom/geometry_interface_parameters.h"
#include "sizing_func/sizing_field_interface.h"
#include "surface/SurfacePolygonMesh_cvt.h"
#include "tetgrid_dt/tetrahedral_mesh_parameters.h"

#include <cstddef>
#include <string>

namespace TiGER {
struct Geometry;

namespace voromesh_cvt {

struct PreparedSurface_cvt {
    TiGER::SurfaceMesh mesh;
    std::string backendName;
    size_t initialIntersectionPairs = 0;
    size_t finalIntersectionPairs = 0;
    bool repairApplied = false;
    bool remeshApplied = false;
    bool runnerApplied = false;
    bool fallbackApplied = false;
};

struct CvtSizingContext_cvt {
    TiGER::SizingFunction sizing;
    double base_h = 1.0;
    double surface_runner_h = 1.0;
    double surface_carrier_h = 1.0;
    double core_tet_h = 1.0;
    double bl_first_height = 0.08;
    double merge_tolerance = 1.0e-9;
};

Tiger_API const char* surfaceCarrierBackendName_cvt(TiGER::SurfaceCarrierBackend_cvt backend);

Tiger_API double estimateSurfaceBaseSize_cvt(const TiGER::SurfaceMesh& referenceSurface);

Tiger_API CvtSizingContext_cvt makeSizingContext_cvt(
    const TiGER::SurfaceMesh& referenceSurface,
    const TiGER::SizingFunction& userSizing,
    const TiGER::polyMeshCvtParameters& args,
    double baseSizeOverride = 0.0);

Tiger_API TiGER::SurfaceMesh prepareSurfaceCarrierInput_cvt(
    TiGER::Geometry& geometry,
    const TiGER::SurfaceMesh& tessellatedSurface,
    const TiGER::generateStlParameters& tessArgs,
    TiGER::SurfaceCarrierBackend_cvt backend,
    PreparedSurface_cvt* report = nullptr);

Tiger_API TiGER::SurfaceMesh prepareSurfaceCarrierInput_cvt(
    TiGER::Geometry& geometry,
    const TiGER::SurfaceMesh& tessellatedSurface,
    const TiGER::generateStlParameters& tessArgs,
    TiGER::SurfaceCarrierBackend_cvt backend,
    const CvtSizingContext_cvt& sizingCtx,
    PreparedSurface_cvt* report = nullptr);

Tiger_API TiGER::SurfaceMesh prepareSurfaceCarrierInput_cvt(
    TiGER::Geometry& geometry,
    const TiGER::generateStlParameters& tessArgs,
    const TiGER::polyMeshCvtParameters& args,
    PreparedSurface_cvt* report = nullptr);

Tiger_API void volumeMeshToPolyMesh_cvt(TiGER::VolumeMesh& volMesh,
                                        polyMesh_cvt& outMesh,
                                        polyMeshCvtParameters args = polyMeshCvtParameters());

Tiger_API void surfaceMeshToPolyMesh_cvt(const TiGER::SurfaceMesh& surfMesh,
                                         polyMesh_cvt& outMesh,
                                         polyMeshCvtParameters args = polyMeshCvtParameters());

Tiger_API void surfaceMeshToPolyMesh_cvt(const TiGER::SurfaceMesh& surfMesh,
                                         polyMesh_cvt& outMesh,
                                         const TiGER::TetrahedraParameters& tetArgs,
                                         const TiGER::SizingFunction& sizing,
                                         polyMeshCvtParameters args = polyMeshCvtParameters());

Tiger_API void surfacePolygonMeshToPolyMesh_cvt(const SurfacePolygonMesh_cvt& surfMesh,
                                                polyMesh_cvt& outMesh,
                                                const TiGER::TetrahedraParameters& tetArgs,
                                                const TiGER::SizingFunction& sizing,
                                                polyMeshCvtParameters args = polyMeshCvtParameters());

Tiger_API TiGER::SurfaceMesh generatePlanarSurfaceCcvtMesh_cvt(
    const TiGER::SurfaceMesh& cadFaceMesh,
    const TiGER::SizingFunction& sizing,
    double fallbackSize,
    int maxSubdivisionsPerDirection = 32);

Tiger_API TiGER::SurfaceMesh generateSurfaceCcvtMesh_cvt(
    const TiGER::SurfaceMesh& cadFaceMesh,
    const TiGER::SizingFunction& sizing,
    double fallbackSize,
    int maxSubdivisionsPerDirection = 32);

Tiger_API void geometryFileToPolyMesh_cvt(const std::string& geometryFile,
                                          polyMesh_cvt& outMesh,
                                          polyMeshCvtParameters args = polyMeshCvtParameters());

Tiger_API void geometryFileToPolyMesh_cvt(const std::string& geometryFile,
                                          polyMesh_cvt& outMesh,
                                          const TiGER::readModelParameters& readArgs,
                                          TiGER::generateStlParameters tessArgs,
                                          const TiGER::TetrahedraParameters& tetArgs,
                                          const TiGER::SizingFunction& sizing,
                                          polyMeshCvtParameters args = polyMeshCvtParameters());

Tiger_API bool writeCGNS_cvt(const std::string& fileName, const polyMesh_cvt& mesh);

Tiger_API bool geometryFileToCGNS_cvt(const std::string& geometryFile,
                                      const std::string& cgnsFile,
                                      polyMeshCvtParameters args = polyMeshCvtParameters());

} // namespace voromesh_cvt
} // namespace TiGER

#endif
