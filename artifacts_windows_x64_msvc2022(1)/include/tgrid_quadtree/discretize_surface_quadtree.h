#pragma once

#include "discretize_surface_quadtree_parameters.h"

namespace TiGER {
namespace discretize_surface {

/**
 * @brief 基于四叉树策略对二维表面网格执行离散。
 *
 * 该接口根据 `QuadTreeParameters` 中定义的全局尺寸约束、区域尺寸控制、
 * 边界尺寸控制以及凸多边形局部尺寸控制，对输入表面网格进行四叉树离散，
 * 并将结果写入输出网格。
 *
 * @param[in]  input  输入表面网格。
 * @param[in]  args   四叉树离散参数。
 * @param[out] output 输出表面网格。
 */
Tiger_API void TGrid_QuadTree(const SurfaceMesh &input,
                              const QuadTreeParameters &args,
                              SurfaceMesh &output);

} // namespace discretize_surface
} // namespace TiGER
