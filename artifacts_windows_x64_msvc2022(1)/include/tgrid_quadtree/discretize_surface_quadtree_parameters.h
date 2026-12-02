#pragma once

#include "common/parameters.h"

namespace TiGER {

/**
 * @brief 四叉树二维网格离散参数。
 *
 * 该参数类用于控制四叉树离散过程中不同区域、边界和凸多边形区域的
 * 目标网格尺寸。参数继承自 `APIPara`，可通过框架统一的参数接口进行
 * 设置与读取。
 */
struct QuadTreeParameters : public APIPara {

    /// @name 设置程序输出信息
    /// @{
    // /**
    //  * @brief 是否启动调试, 若是则打印输入面网格
    //  */
    // DECLARE_PROPERTY(bool, debug, false);

    /**
     * @brief 并行线程数大小，默认为1
     */
    DECLARE_PROPERTY(int, nthread, 1);

    /**
     * @brief 控制日志级别: 0-error; 1-error, warn; 2-error, warn, info;
     */
    DECLARE_PROPERTY(int, infoLevel, 0);


    /// @}

    /// @name 全局尺寸约束
    /// @{

    /**
     * @brief x 方向允许的最小网格尺寸。
     */
    DECLARE_PROPERTY(double, minSize_x);

    /**
     * @brief x 方向允许的最大网格尺寸。
     */
    DECLARE_PROPERTY(double, maxSize_x);

    /**
     * @brief y 方向允许的最小网格尺寸。
     */
    DECLARE_PROPERTY(double, minSize_y);

    /**
     * @brief y 方向允许的最大网格尺寸。
     */
    DECLARE_PROPERTY(double, maxSize_y);
    /// @}

    /// @name 区域尺寸控制
    /// @{

    /**
     * @brief 需要施加局部尺寸约束的区域编号列表。
     */
    DECLARE_PROPERTY(std::vector<int>, region_ids);

    /**
     * @brief 每个区域对应的目标网格尺寸。
     *
     * 每个元素为 `arrayd2` 类型，其中：
     * - `[0]` 表示 x 方向目标尺寸；
     * - `[1]` 表示 y 方向目标尺寸。
     *
     * 该数组长度应与 `region_ids` 保持一致。
     * 当前规则对整个区域整体生效，不区分区域内部是否还包含其他子区域。
     */
    DECLARE_PROPERTY(std::vector<arrayd2>, region_sizes);
    /// @}

    /// @name 边界尺寸控制
    /// @{

    /**
     * @brief 需要施加边界尺寸控制的区域编号列表。
     */
    DECLARE_PROPERTY(std::vector<int>, boundary_ids);

    /**
     * @brief 每个边界区域的起始尺寸。
     *
     * 该数组长度应与 `boundary_ids` 保持一致。
     */
    DECLARE_PROPERTY(std::vector<double>, boundary_sizes);

    /**
     * @brief 边界尺寸向区域内部扩展时的增长率。
     *
     * 所有取值都应严格大于 0。
     */
    DECLARE_PROPERTY(std::vector<double>, growthratios);
    /// @}

    /// @name 凸多边形区域尺寸控制
    /// @{

    /**
     * @brief 需要施加局部尺寸控制的凸多边形区域集合。
     *
     * 外层向量表示多个多边形区域，内层向量按逆时针顺序存储顶点坐标。
     * 每个顶点使用 `arrayd2` 表示，即 `(x, y)`。
     */
    DECLARE_PROPERTY(std::vector<std::vector<arrayd2>>, polygons);

    /**
     * @brief 每个凸多边形区域对应的目标网格尺寸。
     *
     * 每个元素为 `arrayd2` 类型，其中：
     * - `[0]` 表示 x 方向目标尺寸；
     * - `[1]` 表示 y 方向目标尺寸。
     *
     * 该数组长度应与 `polygons` 保持一致，且对整个凸多边形区域整体生效。
     */
    DECLARE_PROPERTY(std::vector<arrayd2>, polygon_sizes);
    /// @}
};

} // namespace TiGER