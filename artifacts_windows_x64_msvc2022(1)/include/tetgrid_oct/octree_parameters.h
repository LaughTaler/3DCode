#pragma once

#include "common/parameters.h"

namespace TiGER {

/**
 * @brief 八叉树网格生成基础参数类
 * @note 提供八叉树生成的全局控制参数
 */
struct OCTParameters : public APIPara {
    /// 是否启用调试模式，启用后在debug配置下会导出中间结果
    DECLARE_PROPERTY(bool, debug, false);

    /// 并行线程数，0表示自动检测
    DECLARE_PROPERTY(int, nthread, 1);

    /// 输出信息级别：0-仅错误信息，1-警告和错误信息，2-详细信息
    DECLARE_PROPERTY(int, infoLevel, 0);

    /// 几何容差
    DECLARE_PROPERTY(double, eps, 1e-12);

    /// 背景包围盒，格式为 [xmin, xmax, ymin, ymax, zmin, zmax]
    /// @note 若不设置则自动根据输入模型计算
    DECLARE_PROPERTY(std::vector<double>, background);

    /// 区域分块信息，格式为 [[v1, v2, v3, ...], [v4, v5, v6, ...], ...]
    /// @note 表示每个区域包含的三角形面片ID列表
    DECLARE_PROPERTY(std::vector<std::vector<int>>, block);

    /// 约束边列表，格式为 [v1, v2, v3, v4, ...]，表示边 (v1, v2), (v3, v4), ...
    DECLARE_PROPERTY(std::vector<int>, constraintEdges);
};

/**
 * @brief 各向异性八叉树网格生成参数类
 * @note 支持多种加密策略的组合使用
 */
struct AnisotropyOCTParameters : public OCTParameters {
    /// 全局尺寸控制参数，格式为 [xmin, xmax, ymin, ymax, zmin, zmax]
    /// @note 表示在三个方向上的目标单元尺寸，作为所有加密的默认参考
    DECLARE_PROPERTY(std::vector<double>, globalSize);

    /// 边界加密分层数，控制向边界外扩展的加密层数
    DECLARE_PROPERTY(int, interSteps, 2);

    /// 加密边界列表，两两一对
    /// @note 若边界对相同，则对当前元素的所有边界进行加密
    DECLARE_PROPERTY(std::vector<int>, boundaryPair);

    /// 加密尺寸列表，格式与boundaryPair对应，表示每个边界的目标加密尺寸
    DECLARE_PROPERTY(std::vector<double>, normalSizes);

    /// 加密层尺寸增长率，格式与boundaryPair对应
    /// @note 表示沿加密层方向的网格尺寸增长倍数
    DECLARE_PROPERTY(std::vector<double>, growthRatio);

    /// 包围盒列表，格式为 [xmin, xmax, ymin, ymax, zmin, zmax]
    /// @note 表示需要加密的每个包围盒的范围
    DECLARE_PROPERTY(std::vector<double>, box);

    /// 包围盒加密尺寸列表，格式与box对应
    /// @note 每个box对应一个3元组 [[xSizes], [ySizes], [zSizes]]，其中：
    ///       - size() == 0 时表示该轴不施加尺寸约束
    ///       - size() == 1 时该轴使用单一目标尺寸
    ///       - size() == 2 时表示该轴两端尺寸，沿该轴分块并按倍增/减方式过渡细化
    ///       - size() > 2 时表示该轴的分块尺寸列表，沿该轴分块并按倍增/减方式过渡细化
    DECLARE_PROPERTY(std::vector<std::vector<double>>, boxSizes);

    /// 区域加密元素列表，格式为元素ID列表
    /// @note 如 [0, 2, 5] 表示加密元素 0、2、5 的所有边界和内部
    DECLARE_PROPERTY(std::vector<int>, regionElements);

    /// 区域加密尺寸列表，格式与boxSizes对应
    /// @note 表示每个区域的目标加密尺寸
    DECLARE_PROPERTY(std::vector<std::vector<double>>, regionSizes);
};
} // namespace TiGER
