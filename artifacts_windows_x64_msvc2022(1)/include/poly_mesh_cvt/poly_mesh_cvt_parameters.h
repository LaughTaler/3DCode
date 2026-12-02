#ifndef _TIGER_POLY_MESH_CVT_PARAMETERS_H_
#define _TIGER_POLY_MESH_CVT_PARAMETERS_H_

#include "../common/parameters.h"
#include <vector>

namespace TiGER {

enum class SurfaceCarrierBackend_cvt {
    SurfaceMeshRunnerAftDt = 0,
    TigerRemeshCertified = 1,
    TessellateTigerCertified = 2
};

struct polyMeshCvtParameters : public APIPara {
public:
    polyMeshCvtParameters()
        : NumSites(100),
          MaxIter(200),
          GradTol(1e-5),
          Seed(42),
          UseAcceleratedSearch(true),
          UsePLBFGS(true),
          UseExactEnergy(false),
          TetSize(1.0),
          UseBoundaryAwareSeeds(false),
          SurfaceSeedRatio(0.25),
          SurfaceOffsetRatio(0.2),
          MinSeedDistanceRatio(0.0),
          SurfaceLloydIter(0),
          UseSurfaceCcvt(false),
          SurfaceCcvtMaxSubdivisionsPerDirection(32),
          SurfaceCcvtFallbackSizeRatio(1.0),
          FeatureSeedRatio(0.0),
          FeatureAngleDeg(35.0),
          UseBoundaryLayer(false),
          BoundaryLayerCount(1),
          BoundaryLayerFirstHeight(0.05),
          BoundaryLayerGrowth(1.8),
          BoundaryLayerRegionIds({}),
          BoundaryLayerCountVec({}),
          BoundaryLayerFirstHeightVec({}),
          BoundaryLayerGrowthVec({}),
          BoundaryLayerMinFaceArea(1.0e-14),
          BoundaryLayerMinCellVolume(1.0e-14),
          BoundaryLayerMaxNonOrthAngleDeg(75.0),
          BoundaryLayerMaxSkewness(10.0),
          BoundaryLayerPlanarityTol(1.0e-6),
          BoundaryLayerCollisionCheck(true),
          BoundaryLayerCollisionClearance(1.0e-10),
          BoundaryLayerNormalSmoothIter(8),
          BoundaryLayerNormalSmoothAlpha(0.45),
          BoundaryLayerNormalMinFaceDot(0.25),
          UseConformalInterface(true),
          InterfaceOwnerSeedOffsetRatio(0.35),
          InterfaceProtectionDepthRatio(1.2),
          InterfaceConformityTol(1.0e-8),
          InterfaceConformityStrict(false),
          DegenerateCellVolumeRatio(1.0e-15),
          DegenerateCellStrict(false),
          MinPolyEdgeLengthRatio(0.02),
          MinPolyEdgeLengthAbs(1.0e-12),
          MinPolyFaceAreaRatio(1.0e-14),
          MinPolyCellVolumeRatio(1.0e-14),
          PolyQualityStrict(false),
          UseShortEdgeCollapse(true),
          ShortEdgeCollapseMaxPasses(3),
          CurvatureWeight(2.0),
          SurfaceRunnerSizeRatio(5.0),
          SurfaceCarrierSizeRatio(1.0),
          CoreTetSizeRatio(1.0),
          BoundaryLayerFirstHeightRatio(0.08),
          MergeToleranceRatio(1.0e-9),
          SurfaceCarrierBackend(SurfaceCarrierBackend_cvt::SurfaceMeshRunnerAftDt) {}

    DEFINE_SETTER(int, NumSites, polyMeshCvtParameters, 100);
    DEFINE_SETTER(int, MaxIter, polyMeshCvtParameters, 200);
    DEFINE_SETTER(double, GradTol, polyMeshCvtParameters, 1e-5);
    DEFINE_SETTER(int, Seed, polyMeshCvtParameters, 42);
    DEFINE_SETTER(bool, UseAcceleratedSearch, polyMeshCvtParameters, true);
    DEFINE_SETTER(bool, UsePLBFGS, polyMeshCvtParameters, true);
    DEFINE_SETTER(bool, UseExactEnergy, polyMeshCvtParameters, false);
    DEFINE_SETTER(double, TetSize, polyMeshCvtParameters, 1.0);
    DEFINE_SETTER(bool, UseBoundaryAwareSeeds, polyMeshCvtParameters, false);
    DEFINE_SETTER(double, SurfaceSeedRatio, polyMeshCvtParameters, 0.25);
    DEFINE_SETTER(double, SurfaceOffsetRatio, polyMeshCvtParameters, 0.2);
    DEFINE_SETTER(double, MinSeedDistanceRatio, polyMeshCvtParameters, 0.0);
    DEFINE_SETTER(int, SurfaceLloydIter, polyMeshCvtParameters, 0);
    DEFINE_SETTER(bool, UseSurfaceCcvt, polyMeshCvtParameters, false);
    DEFINE_SETTER(int, SurfaceCcvtMaxSubdivisionsPerDirection, polyMeshCvtParameters, 32);
    DEFINE_SETTER(double, SurfaceCcvtFallbackSizeRatio, polyMeshCvtParameters, 1.0);
    DEFINE_SETTER(double, FeatureSeedRatio, polyMeshCvtParameters, 0.0);
    DEFINE_SETTER(double, FeatureAngleDeg, polyMeshCvtParameters, 35.0);
    DEFINE_SETTER(bool, UseBoundaryLayer, polyMeshCvtParameters, false);
    DEFINE_SETTER(int, BoundaryLayerCount, polyMeshCvtParameters, 1);
    DEFINE_SETTER(double, BoundaryLayerFirstHeight, polyMeshCvtParameters, 0.05);
    DEFINE_SETTER(double, BoundaryLayerGrowth, polyMeshCvtParameters, 1.8);
    DEFINE_SETTER(std::vector<int>, BoundaryLayerRegionIds, polyMeshCvtParameters, {});
    DEFINE_SETTER(std::vector<int>, BoundaryLayerCountVec, polyMeshCvtParameters, {});
    DEFINE_SETTER(std::vector<double>, BoundaryLayerFirstHeightVec, polyMeshCvtParameters, {});
    DEFINE_SETTER(std::vector<double>, BoundaryLayerGrowthVec, polyMeshCvtParameters, {});
    DEFINE_SETTER(double, BoundaryLayerMinFaceArea, polyMeshCvtParameters, 1.0e-14);
    DEFINE_SETTER(double, BoundaryLayerMinCellVolume, polyMeshCvtParameters, 1.0e-14);
    DEFINE_SETTER(double, BoundaryLayerMaxNonOrthAngleDeg, polyMeshCvtParameters, 75.0);
    DEFINE_SETTER(double, BoundaryLayerMaxSkewness, polyMeshCvtParameters, 10.0);
    DEFINE_SETTER(double, BoundaryLayerPlanarityTol, polyMeshCvtParameters, 1.0e-6);
    DEFINE_SETTER(bool, BoundaryLayerCollisionCheck, polyMeshCvtParameters, true);
    DEFINE_SETTER(double, BoundaryLayerCollisionClearance, polyMeshCvtParameters, 1.0e-10);
    DEFINE_SETTER(int, BoundaryLayerNormalSmoothIter, polyMeshCvtParameters, 8);
    DEFINE_SETTER(double, BoundaryLayerNormalSmoothAlpha, polyMeshCvtParameters, 0.45);
    DEFINE_SETTER(double, BoundaryLayerNormalMinFaceDot, polyMeshCvtParameters, 0.25);
    DEFINE_SETTER(bool, UseConformalInterface, polyMeshCvtParameters, true);
    DEFINE_SETTER(double, InterfaceOwnerSeedOffsetRatio, polyMeshCvtParameters, 0.35);
    DEFINE_SETTER(double, InterfaceProtectionDepthRatio, polyMeshCvtParameters, 1.2);
    DEFINE_SETTER(double, InterfaceConformityTol, polyMeshCvtParameters, 1.0e-8);
    DEFINE_SETTER(bool, InterfaceConformityStrict, polyMeshCvtParameters, false);
    DEFINE_SETTER(double, DegenerateCellVolumeRatio, polyMeshCvtParameters, 1.0e-15);
    DEFINE_SETTER(bool, DegenerateCellStrict, polyMeshCvtParameters, false);
    DEFINE_SETTER(double, MinPolyEdgeLengthRatio, polyMeshCvtParameters, 0.02);
    DEFINE_SETTER(double, MinPolyEdgeLengthAbs, polyMeshCvtParameters, 1.0e-12);
    DEFINE_SETTER(double, MinPolyFaceAreaRatio, polyMeshCvtParameters, 1.0e-14);
    DEFINE_SETTER(double, MinPolyCellVolumeRatio, polyMeshCvtParameters, 1.0e-14);
    DEFINE_SETTER(bool, PolyQualityStrict, polyMeshCvtParameters, false);
    DEFINE_SETTER(bool, UseShortEdgeCollapse, polyMeshCvtParameters, true);
    DEFINE_SETTER(int, ShortEdgeCollapseMaxPasses, polyMeshCvtParameters, 3);
    DEFINE_SETTER(double, CurvatureWeight, polyMeshCvtParameters, 2.0);
    DEFINE_SETTER(double, SurfaceRunnerSizeRatio, polyMeshCvtParameters, 5.0);
    DEFINE_SETTER(double, SurfaceCarrierSizeRatio, polyMeshCvtParameters, 1.0);
    DEFINE_SETTER(double, CoreTetSizeRatio, polyMeshCvtParameters, 1.0);
    DEFINE_SETTER(double, BoundaryLayerFirstHeightRatio, polyMeshCvtParameters, 0.08);
    DEFINE_SETTER(double, MergeToleranceRatio, polyMeshCvtParameters, 1.0e-9);
    DEFINE_SETTER(SurfaceCarrierBackend_cvt,
                  SurfaceCarrierBackend,
                  polyMeshCvtParameters,
                  SurfaceCarrierBackend_cvt::SurfaceMeshRunnerAftDt);
};

} // namespace TiGER

#endif
