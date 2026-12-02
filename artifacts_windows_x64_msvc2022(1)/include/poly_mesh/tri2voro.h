#ifndef __TIGER_TRI2VORO_H__
#define __TIGER_TRI2VORO_H__


#include "polymesh_data_struct.h"
#include "polymesh_data_for_bl.h"
#include "prisms.h"
#include "tri2voro_parameters.h"
#include "cgns_io.h"
#include "Voro_mesh_quality.h"
#include "PolyhedralSmoother.h"
#include "ParallelPolyMeshLBFGSOptimizer.h"
#include "VoroTools.h"

namespace TiGER {
    namespace voromesh{
        Tiger_API void tir2voro(TiGER::VolumeMesh& volMesh, 
                                polyMesh& outMesh, 
                                tri2voroParameters args = tri2voroParameters());

        Tiger_API void tir2voro(TiGER::VolumeMesh& volMesh, 
                                TiGER::SurfaceMesh& surfMesh_in, 
                                polyMesh& outMesh, 
                                tri2voroParameters args = tri2voroParameters());

        Tiger_API void pre_tir2voro(TiGER::SurfaceMesh& surfMesh_fullayer, 
                                    TiGER::SurfaceMesh& surfMesh_in, 
                                    PrimalDualMapping_1& pdmap_fullayer, 
                                    PrimalDualMapping_1& pdmap_in);

        Tiger_API void tir2voro(TiGER::VolumeMesh& volMesh, 
                                TiGER::SurfaceMesh& surfMesh_in, 
                                polyMesh& outMesh, 
                                PrimalDualMapping_1& pdmap_in, 
                                tri2voroParameters args = tri2voroParameters());

        // Tiger_API void tir2voro(TiGER::VolumeMesh& volMesh, 
        //                         TiGER::SurfaceMesh& surfMesh_in, 
        //                         TiGER::SurfaceMesh& bounding_box,
        //                         polyMesh& outMesh, 
        //                         PrimalDualMapping_1& pdmap_out, 
        //                         tri2voroParameters args = tri2voroParameters());

        // Tiger_API void tir2voro(TiGER::VolumeMesh& volMesh, 
        //                         TiGER::SurfaceMesh& surfMesh_in, 
        //                         TiGER::SurfaceMesh& bounding_box,
        //                         polyMesh& outMesh, 
        //                         PrimalDualMapping_1& pdmap_out, 
        //                         tri2voroParameters args = tri2voroParameters());

        Tiger_API void tir2voro_prism(TiGER::VolumeMesh& volMesh,
                                    polyMesh& outMesh,
                                    double featureAngle = 60.0);

        Tiger_API void tir2voro_fullayer(TiGER::SurfaceMesh& surfMesh, 
                                         TiGER::SurfaceMesh& surfMesh_out,                             
                                         polyMesh& outMesh, 
                                         PrimalDualMapping_1& pdmap_out,
                                         tri2voroParameters args = tri2voroParameters());

        Tiger_API void classifyAndSmoothPolyMesh(polyMesh& mesh,
                                                 tri2voroParameters args = tri2voroParameters(),
                                                 const SmootherParams& smootherParams = SmootherParams());

        Tiger_API ParallelPolyMeshLBFGSOptimizerResult optimizePolyMeshConditionNumber(
            polyMesh& mesh,
            const ParallelPolyMeshLBFGSOptimizerConfig& optimizerConfig = ParallelPolyMeshLBFGSOptimizerConfig());

        Tiger_API void mergeClassifyAndSmoothPolyMesh(polyMesh& mesh1,
                                                       polyMesh& mesh2,
                                                       polyMesh& outMesh,
                                                       tri2voroParameters args = tri2voroParameters(),
                                                       double mergeEps = 1e-8,
                                                       const SmootherParams& smootherParams = SmootherParams());
    }
}


#endif

