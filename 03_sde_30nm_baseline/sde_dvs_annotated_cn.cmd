; =====================================================================
; 【重要提示】本文件仅作学习阅读使用，请勿直接导入 Linux SDE 运行
; （避免中文编码问题）；上机运行请使用同目录 sde_dvs_runnable_en.cmd
; =====================================================================
; 文件定位：3D 30 nm NMOS FinFET（全界面与电极表面保形 Offset 版）中文精讲版
; 坐标系与单位：+z 垂直向上 | x = 沟道方向（源 -> 漏） | y = 硅鳍宽度方向
; 长度单位：um（1 um = 1000 nm） | 掺杂浓度单位：cm^-3
; =====================================================================

; 清空 SDE 内存中的历史几何体、掺杂分布与网格定义，确保每次从干净画布起步
(sde:clear)
; 设置工艺/建模坐标系朝向："+z" 表示垂直向上为正方向（与 Sentaurus 工艺习惯一致）
(sde:set-process-up-direction "+z")

; -------------------- 第 1 段：顶部集中参数区 ------------------------
; 【工程规范】所有可变器件尺寸、掺杂浓度与网格控制参数全部集中在最顶部，
; 后续坐标和区域构建一律引用这些变量，改一个尺寸即可全局联动。

(define devType   "NMOS")  ; 器件极性开关："NMOS" 或 "PMOS"，决定沟道与源漏的掺杂元素
(define Lgate     0.030)   ; 栅极沟道长度 Lg = 30 nm（占据 x = 0.000 ~ 0.030 um）
(define Lsource   0.015)   ; 源端延伸区长度 = 15 nm（占据 x = -0.015 ~ 0.000 um）
(define Ldrain    0.015)   ; 漏端延伸区长度 = 15 nm（占据 x = 0.030 ~ 0.045 um）
(define Hfin      0.040)   ; STI 绝缘层顶面（z=0）之上的有效硅鳍高度 = 40 nm
(define Wfin      0.014)   ; z=0 平面处的硅鳍底部宽度 = 14 nm（对称分布于 y = -7 ~ +7 nm）
(define FinAngle  86.0)    ; 硅鳍侧壁倾角 = 86 deg（模拟真实干法刻蚀倾斜形貌）
(define Rfin      0.0030)  ; 硅鳍顶部双侧圆角半径 = 3.0 nm（削弱尖角电场集中效应）
(define Tox       0.0020)  ; 保形高 k 栅介质 HfO2 厚度 = 2.0 nm
(define Hsti      0.060)   ; 浅槽隔离 STI（SiO2）深度 = 60 nm（z = 0 ~ -0.060 um）
(define Hbulk     0.200)   ; 底层体硅衬底厚度 = 200 nm（z = -0.060 ~ -0.260 um）

; 掺杂浓度参数（单位：cm^-3）
(define Nchannel  1.0e17)  ; 沟道区轻掺杂浓度（NMOS 用硼 Boron），抑制穿通并调控阈值电压
(define Nsd       1.0e20)  ; 源漏区重掺杂浓度（NMOS 用磷 Phosphorus），降低串联寄生电阻
(define Nbulk     1.0e15)  ; 鳍脚与体硅极轻掺杂浓度，减小体电容与衬底漏电

; 全界面保形 Offset 网格配平参数（针对 Rfin = 3.0 nm、Tox = 2.0 nm、鳍顶宽约 8.4 nm 校核）
; 数学公式：第 N 层累计总厚度 D = h0 * (f^N - 1) / (f - 1)
(define use_offset 1)      ; 网格模式开关：1 = 开启全界面保形 Offset 网格；0 = 退回轴对齐 MaxLenInt 网格
(define h_si_gox   0.00030) ; 沟道硅 <- HfO2 界面首层厚度 h0 = 0.30 nm（精准解析反型层载流子）
(define f_si_gox   1.30)    ; 扩张公比 f = 1.30；4 层总厚 = 0.30*(1.3^4-1)/0.3 = 1.856 nm < Rfin(3.0 nm)
(define h_si_gas   0.00040) ; 源漏硅 <- Gas 界面（外侧壁/圆角/源漏电极端面）首层厚度 h0 = 0.40 nm
(define f_si_gas   1.35)    ; 扩张公比 f = 1.35；3 层总厚 = 1.669 nm（即使 4 层 2.653 nm 亦 < 3.0 nm）
(define h_si_sti   0.00050) ; 硅 <- SiO2（STI 隔离槽界面）首层厚度 h0 = 0.50 nm
(define f_si_sti   1.35)    ; 扩张公比 f = 1.35；3 层总厚 = 2.086 nm（鳍脚底宽 14~22.39 nm，空间充裕）
(define lvl_si     4)       ; 硅材料内允许生长的最大 Offset 层数上限 = 4 层

(define h_ox_both  0.00035) ; HfO2 <- Silicon 与 Gas（内界面 + 外栅极表面）首层厚度 h0 = 0.35 nm
(define f_ox_both  1.25)    ; 扩张公比 f = 1.25；单侧 2 层总厚 0.7875 nm，双侧合计 1.575 nm < Tox(2.0 nm)
(define lvl_ox     2)       ; HfO2 每侧最多 2 层，中心残缝 0.425 nm 顺接第 2 层 0.4375 nm，总计 5 层

; SWB 节点宏变量：在 SWB 环境下运行时，@node@ 会自动被替换为节点编号（如 n1、n2）
; 最终生成 n1_bnd.tdr、n1_msh.cmd、n1_msh.tdr 与 n1_msh.log
(define outname    "n@node@")

; -------------------- 自动派生坐标与掺杂元素种类 ---------------------
; 【派生联动】利用三角函数与加减法自动推导边界坐标，避免手动改尺寸时产生错位
(define sin_theta (sin (/ (* FinAngle PI) 180.0))) ; 将角度制 86 deg 转为弧度后求 sin(theta) ≈ 0.99756
(define Xmin      (* -1.0 Lsource))                ; 器件 X 向左边界：-0.015 um
(define Xmax      (+ Lgate Ldrain))                ; 器件 X 向右边界：+0.045 um
(define Ltotal    (+ Lsource Lgate Ldrain))        ; 器件 X 向总长度： 0.060 um
(define Ymin      (* -1.0 Wfin))                   ; 模拟域 Y 向左边界：-0.014 um（两倍半宽以容纳 STI）
(define Ymax      Wfin)                            ; 模拟域 Y 向右边界：+0.014 um
(define Yfin_l    (/ Wfin -2.0))                   ; z=0 处硅鳍左底角坐标：-0.007 um
(define Yfin_r    (/ Wfin  2.0))                   ; z=0 处硅鳍右底角坐标：+0.007 um
(define Zsti_bot  (* -1.0 Hsti))                   ; STI 底部 Z 坐标：-0.060 um
(define Zmin      (- 0.0 Hsti Hbulk))              ; 衬底最底面 Z 坐标：-0.260 um
(define Zgate_top (+ Hfin (* 2.0 Tox)))            ; 临时栅铝盒顶面 Z 坐标：0.044 um（高于 HfO2 顶面 2 nm）

; Scheme 条件表达式 (if 判断 真值分支 假值分支)：
; string=? 用于严格比对字符串，自动匹配 NMOS / PMOS 对应的施主与受主杂质名称
(define dopCh (if (string=? devType "NMOS") "BoronActiveConcentration" "PhosphorusActiveConcentration"))
(define dopSD (if (string=? devType "NMOS") "PhosphorusActiveConcentration" "BoronActiveConcentration"))

; -------------------- 第 2 段：可复用封装函数区 -----------------------
; 【Scheme 语法铁律】在 lambda 函数体内部，所有的局部变量 (define ...)
; 必须集中在函数体最顶部声明；一旦开始执行动作语句，后续临时绑定须用 (let ...)。

; [封装函数 1] create_trapzoid：在 YZ 平面绘制梯形 -> 沿 X 轴扫掠成 3D 体 -> 可选顶/底倒圆角
; 参数说明：
;   (x0, y0, z0) : 起始底面中心坐标（x0 为拉伸起始截面位置，y0 为中心线，z0 为底面高度）
;   w, h, l      : 梯形底宽 w、垂直高度 h（可传负值向下延伸）、沿 X 拉伸长度 l
;   theta        : 侧壁倾角（角度制）
;   rmater, rname: 材料名称（如 "Silicon"）与区域命名（如 "R.channel"）
;   r_top, r_bot : 顶部圆角半径、底部圆角半径（传 0.0 则不倒圆角）
;   direction    : 拉伸方向（+1 表示沿 +X 拉伸，-1 表示沿 -X 拉伸）
(define create_trapzoid
  (lambda (x0 y0 z0 w h l theta rmater rname r_top r_bot direction)
    ; 以下全部 define 严格置于 lambda 最顶端：
    (define s            (sin (/ (* theta PI) 180.0))) ; sin(theta)
    (define c            (cos (/ (* theta PI) 180.0))) ; cos(theta)
    (define pbot_left_y  (+ y0 (/ w -2.0)))            ; 底边左侧 Y 坐标
    (define pbot_right_y (+ y0 (/ w  2.0)))            ; 底边右侧 Y 坐标
    ; 几何公式：pdy = h * cot(theta) = h * cos(theta) / sin(theta)
    ; 当 h > 0 时顶边向内收缩（Wtop ≈ 8.406 nm）；当 h < 0（如 R.fin_bulk）时下端自动外扩至 22.39 nm
    (define pdy          (* h (/ c s)))
    (define ptop_left_y  (+ pbot_left_y  pdy))         ; 顶边左侧 Y 坐标
    (define ptop_right_y (- pbot_right_y pdy))         ; 顶边右侧 Y 坐标
    ; 计算拉伸后的 X 向中点坐标 x_mid，专用于后续精准定位待倒圆角的棱边
    (define x_mid        (+ x0 (/ (* direction l) 2.0)))
    ; 逆时针（或顺时针闭合）构建梯形 4 个顶点的三维坐标表 (list ...)
    (define polygon_list
      (list (position x0 pbot_left_y  z0)
            (position x0 pbot_right_y z0)
            (position x0 ptop_right_y (+ z0 h))
            (position x0 ptop_left_y  (+ z0 h))))
    ; 在 x = x0 平面上生成二维梯形片体 poly，并赋予材料和区域名
    (define poly (sdegeo:create-polygon polygon_list rmater rname))

    ; 沿 X 轴矢量 (l * direction, 0, 0) 将二维面扫掠拉伸成三维实心体（"solid" #t）
    (sdegeo:sweep poly (gvector (* l direction) 0 0)
      (sweep:options "solid" #t "rigid" #f "miter_type" "default"))

    ; 若顶部圆角半径 r_top > 0，则用 begin 组合语句分别选中顶右、顶左两条沿 X 延伸的棱边倒圆角
    (if (> r_top 0)
      (begin
        (sdegeo:fillet (find-edge-id (position x_mid ptop_right_y (+ z0 h))) r_top)
        (sdegeo:fillet (find-edge-id (position x_mid ptop_left_y  (+ z0 h))) r_top)))

    ; 若底部圆角半径 r_bot > 0，则对底右、底左两条棱边倒圆角（本器件底部为直角，传 0.0 跳过）
    (if (> r_bot 0)
      (begin
        (sdegeo:fillet (find-edge-id (position x_mid pbot_right_y z0)) r_bot)
        (sdegeo:fillet (find-edge-id (position x_mid pbot_left_y  z0)) r_bot)))
  )
)

; [封装函数 2] bind_face_contact：单面法绑定平面外端面电极（适用于源、漏、衬底平面电极）
; 参数：cname 电极名；(px, py, pz) 目标面上的任意内点坐标；(r, g, b) 显示颜色
(define bind_face_contact
  (lambda (cname px py pz r g b)
    (sdegeo:define-contact-set cname 4.0 (color:rgb r g b))         ; 注册电极集名称、线宽 4.0 与显示色
    (sdegeo:set-current-contact-set cname)                          ; 激活该电极集为当前操作目标
    (sdegeo:set-contact-faces (find-face-id (position px py pz)))   ; 通过坐标查找所属平面并绑定电极
  )
)

; [封装函数 3] bind_box_gate_contact：临时铝盒删体法绑定 3D 曲面共形栅电极
; 【物理与几何原理】R.gox 外表面包含平面与弧面共 5 张面，逐个找面心极易出错。
; 本函数先在 BAB（旧替换新）模式下生成一个比 HfO2 更大的临时金属铝盒 "Gate_Tmp"，
; 铝盒会被已有硅鳍/栅氧/STI 雕刻成紧贴栅氧外壁的凹槽，然后利用 set-contact-boundary-faces
; 一次性抓取铝盒与器件的全部交界面绑定为 "gate" 电极，最后删除铝盒实体本身，
; 只留下理想零厚度的电学栅电极边界条件。
(define bind_box_gate_contact
  (lambda (cname x1 y1 z1 x2 y2 z2 r g b)
    (sdegeo:set-default-boolean "BAB")                              ; 必须先设为 BAB，防止铝盒吞掉已有结构
    ; 【语法重点】因为上面已经执行了 set-default-boolean 语句，此处不能再写 (define tmp_box ...)，
    ; 必须改用 (let ((变量 值)) ...) 在局部作用域内绑定临时铝盒句柄，否则会报 syntax error！
    (let ((tmp_box (sdegeo:create-cuboid (position x1 y1 z1)
                                         (position x2 y2 z2)
                                         "Aluminum" "Gate_Tmp")))
      (sdegeo:define-contact-set cname 4.0 (color:rgb r g b))       ; 注册 "gate" 电极集
      (sdegeo:set-current-contact-set cname)                        ; 设为当前激活电极集
      (sdegeo:set-contact-boundary-faces tmp_box)                   ; 自动抓取 tmp_box 与器件相接的边界表面
      (sdegeo:delete-region tmp_box)                                ; 删除临时铝实体，仅保留贴体电极面
    )
  )
)

; [封装函数 4] add_const_doping：向指定命名区域注入均匀恒定掺杂
; 【语法重点】(string-append "DP." tag) 将前缀与标签拼成唯一标识符，避免不同区域重名覆盖
(define add_const_doping
  (lambda (tag species conc rname)
    (sdedr:define-constant-profile (string-append "DP." tag) species conc)
    (sdedr:define-constant-profile-region (string-append "PL." tag) (string-append "DP." tag) rname)
  )
)

; [封装函数 5] add_box_refinement：定义长方体局部网格加密窗（窗口 RW + 尺寸规则 RD + 绑定放置 PL）
; 参数：(x1,y1,z1)~(x2,y2,z2) 为加密窗对角；xmax/ymax/zmax 为最大步长；xmin/ymin/zmin 为最小步长
(define add_box_refinement
  (lambda (tag x1 y1 z1 x2 y2 z2 xmax ymax zmax xmin ymin zmin)
    (sdedr:define-refinement-window (string-append "RW." tag) "Cuboid"
      (position x1 y1 z1) (position x2 y2 z2))
    (sdedr:define-refinement-size (string-append "RD." tag)
      xmax ymax zmax xmin ymin zmin)
    (sdedr:define-refinement-placement (string-append "PL." tag)
      (string-append "RD." tag) (string-append "RW." tag))
  )
)

; [封装函数 6] add_mat_offset：设置单向保形 Offset 贴体网格层
; 【物理方向】严格表示：从 matA 与 matB 的交界面出发，向 matA 内部沿着法线方向生长层，
; 首层厚度为 h0，后续每层按公比 factor 递增。注意它具有单向性，不会自动向 matB 内部生长。
(define add_mat_offset
  (lambda (matA matB h0 factor)
    (sdedr:offset-interface "material" matA matB "hlocal" h0 "factor" factor)
  )
)

; -------------------- 第 3 段：装配 7 个三维器件区域 -------------------
; 第一组使用 "ABA"（New Replaces Old：新区域替换旧区域），构建核心硅骨架：
(sdegeo:set-default-boolean "ABA")
(create_trapzoid Xmin  0.0 0.0 Wfin Hfin Lsource FinAngle "Silicon" "R.source"   Rfin 0.0 1) ; 源区 [-15, 0] nm
(create_trapzoid 0.0   0.0 0.0 Wfin Hfin Lgate   FinAngle "Silicon" "R.channel"  Rfin 0.0 1) ; 沟道 [0, 30] nm
(create_trapzoid Lgate 0.0 0.0 Wfin Hfin Ldrain  FinAngle "Silicon" "R.drain"    Rfin 0.0 1) ; 漏区 [30, 45] nm
; 传负高度 Zsti_bot = -0.060，使硅鳍保持 86 度斜率向下延伸进 STI 槽内（底宽扩至 22.39 nm）
(create_trapzoid Xmin  0.0 0.0 Wfin Zsti_bot Ltotal FinAngle "Silicon" "R.fin_bulk" 0.0 0.0 1)

; 第二组切换为 "BAB"（Old Replaces New：已有核心保留，新体自动绕开挖空），构建包覆壳与衬底：
(sdegeo:set-default-boolean "BAB")
; 几何补偿：因侧壁倾斜 theta，底宽左右各外扩 Tox / sin(theta)，高度加 Tox，顶圆角设为 Rfin + Tox，
; 从而保证绕开 R.channel 后在平顶、3 nm 圆角及 86 度斜侧壁上的法向厚度处处严格等于 Tox = 2.0 nm
(create_trapzoid 0.0 0.0 0.0
                 (+ Wfin (* 2.0 (/ Tox sin_theta)))
                 (+ Hfin Tox)
                 Lgate FinAngle "HfO2" "R.gox" (+ Rfin Tox) 0.0 1)
; 大方块 SiO2 借助 BAB 自动扣除已有的 R.fin_bulk，形成左右包裹鳍脚的 STI 浅槽隔离区
(sdegeo:create-cuboid (position Xmin Ymin 0.0)  (position Xmax Ymax Zsti_bot) "SiO2"    "R.STI")
; 底层 200 nm 厚体硅衬底区域
(sdegeo:create-cuboid (position Xmin Ymin Zmin) (position Xmax Ymax Zsti_bot) "Silicon" "R.bulk")

; -------------------- 第 4 段：绑定 4 个电学电极 ---------------------
; 依次绑定源端面、漏端面、体硅底面以及全包覆三维栅电极
(bind_face_contact "source"    Xmin          0.0 (/ Hfin 2.0) 0.0 1.0 0.0) ; 绿色，x = -15 nm 处源端面
(bind_face_contact "drain"     Xmax          0.0 (/ Hfin 2.0) 0.0 0.6 1.0) ; 浅蓝，x = +45 nm 处漏端面
(bind_face_contact "substrate" (/ Lgate 2.0) 0.0 Zmin         1.0 0.8 0.0) ; 金黄，z = -260 nm 衬底底面
; 红色，临时铝盒 x 严格在 [0, Lgate]，R.gox 外延 2 nm 恰好隔离源漏硅鳍，彻底杜绝栅源/栅漏短路
(bind_box_gate_contact "gate"  0.0 Ymin 0.0 Lgate Ymax Zgate_top 1.0 0.0 0.0)

; -------------------- 第 5 段：注入 5 区域掺杂分布 -------------------
; 仅对半导体区域注入掺杂（R.gox 与 R.STI 为绝缘介质不注入杂质）
(add_const_doping "channel"  dopCh Nchannel "R.channel") ; 沟道区 p 型 1.0e17 cm^-3
(add_const_doping "source"   dopSD Nsd      "R.source")  ; 源极区 n+ 1.0e20 cm^-3
(add_const_doping "drain"    dopSD Nsd      "R.drain")   ; 漏极区 n+ 1.0e20 cm^-3
(add_const_doping "bulk"     dopCh Nbulk    "R.bulk")    ; 体硅衬底 p 型 1.0e15 cm^-3
(add_const_doping "fin_bulk" dopCh Nbulk    "R.fin_bulk"); 下延鳍脚 p 型 1.0e15 cm^-3

; -------------------- 第 6 段：多级网格加密与全界面 Offset -----------
; 1. 全局背景加密盒 W.Global（覆盖 -1 ~ +1 um 整个仿真空间）
(sdedr:define-refinement-window "W.Global" "Cuboid" (position -1 -1 -1) (position 1 1 1))
; 【关键排坑】最小尺寸 xmin/ymin/zmin 必须下探至 0.0005 um（0.5 nm）！
; 若最小值过大，挂载在 R.Global 下的 MaxTransDiff 和 MaxLenInt 会被硬性钳位而无法细分。
(sdedr:define-refinement-size   "R.Global" 0.025 0.012 0.030 0.0005 0.0005 0.0005)
; Silicon/SiO2 界面单侧加密（主要面向硅脚与 STI 边界，首层 0.8 nm，渐变因子 1.4）
(sdedr:define-refinement-function "R.Global" "MaxLenInt" "Silicon" "SiO2"    0.0008 1.4)
; Silicon/Silicon 同质界面双侧加密（确保源-沟、沟-漏及鳍脚拼接处平滑过渡）
(sdedr:define-refinement-function "R.Global" "MaxLenInt" "Silicon" "Silicon" 0.0010 1.4 "DoubleSide")
; 按源漏杂质（dopSD = PhosphorusActiveConcentration）梯度每跨 1 个数量级加密，精确捕捉 PN 结耗尽区
(sdedr:define-refinement-function "R.Global" dopSD "MaxTransDiff" 1.0)
(sdedr:define-refinement-placement "P.Global" "R.Global" "W.Global")

; 2. 活性硅鳍 + 源漏延伸区加密盒：覆盖 Xmin ~ Xmax，解析源漏 X 向间距与外侧圆角
(add_box_refinement "fin_all" Xmin (- Yfin_l Tox) -0.004 Xmax (+ Yfin_r Tox) (+ Hfin Tox)
                    0.0025 0.0014 0.0020 0.0012 0.0007 0.0010)

; 3. 沟道与栅叠层核心加密盒：X 向前后外扩 2 nm 以覆盖结区，Y/Z 步长进一步压密以解析 3 nm 曲率
(add_box_refinement "channel_gate" -0.002 (- Yfin_l Tox) 0.0 (+ Lgate 0.002) (+ Yfin_r Tox) (+ Hfin Tox)
                    0.0018 0.0010 0.0015 0.0008 0.0005 0.0006)

; 4. 全界面与电极表面保形 Offset 分支（use_offset = 1 走全界面 Offset，0 则走传统 MaxLenInt）
(if (= use_offset 1)
  (begin
    ; 全局 Offset 默认策略：过渡因子 1.3，默认最高层数 10
    (sdedr:offset-global "hlocal" 0.0 "factor" 1.3 "maxlevel" 10)
    ; 针对特定材料收紧最大 Offset 层数红线，彻底杜绝曲面圆角或超薄栅氧内部碰撞
    (sdedr:offset-block "material" "Silicon" "maxlevel" lvl_si)
    (sdedr:offset-block "material" "HfO2"    "maxlevel" lvl_ox)
    ; [界面 1] Silicon <- HfO2：沟道反型层贴体加密，沿着 86 度斜壁与 3 nm 圆弧法线向硅内生长
    (add_mat_offset "Silicon" "HfO2" h_si_gox f_si_gox)
    ; [界面 2] Silicon <- Gas：源漏延伸区外表面、圆角及源/漏电极端面贴体加密
    (add_mat_offset "Silicon" "Gas"  h_si_gas f_si_gas)
    ; [界面 3] Silicon <- SiO2：STI 隔离槽沟底及鳍脚边界贴体加密
    (add_mat_offset "Silicon" "SiO2" h_si_sti f_si_sti)
    ; [界面 4] HfO2 <- Silicon & Gas：栅氧内界面（贴沟道）与外表面（栅电极接触面）双侧对称生长
    ; 删去临时铝盒后，R.gox 外侧紧邻空间即为 Gas，从而精准包裹 2 nm 栅氧形成 5 层网格
    (add_mat_offset "HfO2" "Silicon" h_ox_both f_ox_both)
    (add_mat_offset "HfO2" "Gas"     h_ox_both f_ox_both)
    ; 传入 "-offset" 标志启用 GenOffset3D 引擎生成三维贴体网格，输出 n1_msh.tdr 与 n1_msh.log
    (sde:build-mesh "-offset" outname)
  )
  (begin
    ; 备选对照分支（Stage 4A 风格）：在 Silicon/HfO2 界面使用常规双侧 MaxLenInt 网格
    (sdedr:define-refinement-function "R.Global" "MaxLenInt" "Silicon" "HfO2" 0.0005 1.4 "DoubleSide")
    (sde:build-mesh outname)
  )
)
