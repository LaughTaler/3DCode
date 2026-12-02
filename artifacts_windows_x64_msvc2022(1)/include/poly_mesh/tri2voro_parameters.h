#ifndef _TRI2VORO_PARAMETERS_H_
#define _TRI2VORO_PARAMETERS_H_
#include "../common/parameters.h"
#include <vector>


namespace TiGER {

struct tri2voroParameters : public APIPara {
public:
    tri2voroParameters() : 
    ExistNonmanifoldEdge(false), 
    FeatureAngle(60.0), 
    Nlayers(6), 
    GrowthRate(1.1), 
    SmoothIter(3), 
    Alpha(0.5),     // 1 means no smooth
    UseFLH(false),
    UseRegion(false),
    UseSmooth(true),
    RespectBoundaryCondition(true)
    {};
    DEFINE_SETTER(bool, ExistNonmanifoldEdge, tri2voroParameters, false);
    DEFINE_SETTER(double, FeatureAngle, tri2voroParameters, 60.0);
    DEFINE_SETTER(int, Nlayers, tri2voroParameters, 6);
    DEFINE_SETTER(double, FirstLayerHeight, tri2voroParameters, 0.1);
    DEFINE_SETTER(bool, UseFLH, tri2voroParameters, false);
    DEFINE_SETTER(bool, UseRegion, tri2voroParameters, false);
    DEFINE_SETTER(bool, UseSmooth, tri2voroParameters, true);
    DEFINE_SETTER(bool, RespectBoundaryCondition, tri2voroParameters, true);
    DEFINE_SETTER(double, GrowthRate, tri2voroParameters, 1.1);
    DEFINE_SETTER(int, SmoothIter, tri2voroParameters, 3);
    DEFINE_SETTER(double, Alpha, tri2voroParameters, 0.5);

};


} // namespace TiGER

#endif
