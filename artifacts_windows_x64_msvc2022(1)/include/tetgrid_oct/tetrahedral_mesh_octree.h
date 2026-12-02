#pragma once

#include "octree_parameters.h"

namespace TiGER {
namespace tetrahedral_mesh {

/**
 * @brief 八叉树网格生成函数
 * @param[in] input 输入的面网格（三角形网格）
 * @param[in] args 生成参数
 * @param[out] output 输出的四面体网格
 * @return 生成是否成功
 * @note 基于八叉树和各向异性尺寸控制生成符合几何边界和尺寸要求的四面体网格
 */
Tiger_API bool TetGrid_OCT(const SurfaceMesh &input,
                           const AnisotropyOCTParameters &args,
                           VolumeMesh &output);

} // namespace tetrahedral_mesh
} // namespace TiGER
