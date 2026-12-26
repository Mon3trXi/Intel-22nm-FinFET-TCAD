; =====================================================================
; SWB sde_dvs.cmd: 3D FinFET with Full-Interface & Contact Offsetting
; Coord: +z up | x = channel (S->D) | y = fin width | Unit: um / cm^-3
; =====================================================================
(sde:clear)
(sde:set-process-up-direction "+z")

; -------------------- 1. Centralized Parameters ----------------------
(define devType   "NMOS")
(define Lgate     0.030)   ; Gate length Lg = 30 nm
(define Lsource   0.015)   ; Source extension = 15 nm
(define Ldrain    0.015)   ; Drain extension  = 15 nm
(define Hfin      0.040)   ; Fin height above STI = 40 nm
(define Wfin      0.014)   ; Fin bottom width at z=0 = 14 nm
(define FinAngle  86.0)    ; Sidewall tilt angle = 86 deg
(define Rfin      0.0030)  ; Top corner fillet radius = 3.0 nm
(define Tox       0.0020)  ; Conformal HfO2 thickness = 2.0 nm
(define Hsti      0.060)   ; STI (SiO2) depth = 60 nm
(define Hbulk     0.200)   ; Bulk Si thickness = 200 nm

; Doping concentrations (cm^-3)
(define Nchannel  1.0e17)
(define Nsd       1.0e20)
(define Nbulk     1.0e15)

; Conformal offset parameters (tuned for Rfin=3nm, Tox=2nm, Wtop=8.4nm)
(define use_offset 1)      ; 1 = conformal offsetting, 0 = axis-aligned MaxLenInt
(define h_si_gox   0.00030) ; Channel Si <- HfO2 first layer = 0.30 nm
(define f_si_gox   1.30)    ; 4 layers -> 1.86 nm (< Rfin = 3.0 nm)
(define h_si_gas   0.00040) ; S/D Si <- Gas (outer fin/contacts) = 0.40 nm
(define f_si_gas   1.35)    ; 3 layers -> 1.76 nm (< Rfin = 3.0 nm)
(define h_si_sti   0.00050) ; Si <- SiO2 (STI interface) = 0.50 nm
(define f_si_sti   1.35)    ; 3 layers -> 2.18 nm
(define lvl_si     4)       ; Max offset layers inside Silicon

(define h_ox_both  0.00035) ; HfO2 <- Silicon & Gas (gate surface) = 0.35 nm
(define f_ox_both  1.25)    ; 2 layers each side -> 1.58 nm total (< Tox = 2.0 nm)
(define lvl_ox     2)       ; Max 2 layers per side in HfO2 (5 layers across Tox)

; SWB node macro (auto-replaced by n1, n2, ... during SWB run)
(define outname    "n@node@")

; Auto-derived coordinates and dopant species
(define sin_theta (sin (/ (* FinAngle PI) 180.0)))
(define Xmin      (* -1.0 Lsource))
(define Xmax      (+ Lgate Ldrain))
(define Ltotal    (+ Lsource Lgate Ldrain))
(define Ymin      (* -1.0 Wfin))
(define Ymax      Wfin)
(define Yfin_l    (/ Wfin -2.0))
(define Yfin_r    (/ Wfin  2.0))
(define Zsti_bot  (* -1.0 Hsti))
(define Zmin      (- 0.0 Hsti Hbulk))
(define Zgate_top (+ Hfin (* 2.0 Tox)))

(define dopCh (if (string=? devType "NMOS") "BoronActiveConcentration" "PhosphorusActiveConcentration"))
(define dopSD (if (string=? devType "NMOS") "PhosphorusActiveConcentration" "BoronActiveConcentration"))

; -------------------- 2. Reusable Helper Functions -------------------
; [Helper 1] 2D trapezoid -> sweep along X -> optional fillets
(define create_trapzoid
  (lambda (x0 y0 z0 w h l theta rmater rname r_top r_bot direction)
    (define s            (sin (/ (* theta PI) 180.0)))
    (define c            (cos (/ (* theta PI) 180.0)))
    (define pbot_left_y  (+ y0 (/ w -2.0)))
    (define pbot_right_y (+ y0 (/ w  2.0)))
    (define pdy          (* h (/ c s)))
    (define ptop_left_y  (+ pbot_left_y  pdy))
    (define ptop_right_y (- pbot_right_y pdy))
    (define x_mid        (+ x0 (/ (* direction l) 2.0)))
    (define polygon_list
      (list (position x0 pbot_left_y  z0)
            (position x0 pbot_right_y z0)
            (position x0 ptop_right_y (+ z0 h))
            (position x0 ptop_left_y  (+ z0 h))))
    (define poly (sdegeo:create-polygon polygon_list rmater rname))

    (sdegeo:sweep poly (gvector (* l direction) 0 0)
      (sweep:options "solid" #t "rigid" #f "miter_type" "default"))

    (if (> r_top 0)
      (begin
        (sdegeo:fillet (find-edge-id (position x_mid ptop_right_y (+ z0 h))) r_top)
        (sdegeo:fillet (find-edge-id (position x_mid ptop_left_y  (+ z0 h))) r_top)))

    (if (> r_bot 0)
      (begin
        (sdegeo:fillet (find-edge-id (position x_mid pbot_right_y z0)) r_bot)
        (sdegeo:fillet (find-edge-id (position x_mid pbot_left_y  z0)) r_bot)))
  )
)

; [Helper 2] Bind a single planar outer face as contact
(define bind_face_contact
  (lambda (cname px py pz r g b)
    (sdegeo:define-contact-set cname 4.0 (color:rgb r g b))
    (sdegeo:set-current-contact-set cname)
    (sdegeo:set-contact-faces (find-face-id (position px py pz)))
  )
)

; [Helper 3] Temp Aluminum box -> bind conformal gate faces -> delete
(define bind_box_gate_contact
  (lambda (cname x1 y1 z1 x2 y2 z2 r g b)
    (sdegeo:set-default-boolean "BAB")
    (let ((tmp_box (sdegeo:create-cuboid (position x1 y1 z1)
                                         (position x2 y2 z2)
                                         "Aluminum" "Gate_Tmp")))
      (sdegeo:define-contact-set cname 4.0 (color:rgb r g b))
      (sdegeo:set-current-contact-set cname)
      (sdegeo:set-contact-boundary-faces tmp_box)
      (sdegeo:delete-region tmp_box)
    )
  )
)

; [Helper 4] Apply constant doping profile to a named region
(define add_const_doping
  (lambda (tag species conc rname)
    (sdedr:define-constant-profile (string-append "DP." tag) species conc)
    (sdedr:define-constant-profile-region (string-append "PL." tag) (string-append "DP." tag) rname)
  )
)

; [Helper 5] Define a local cuboid refinement box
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

; [Helper 6] Grow conformal offset layers into matA from matB boundary
(define add_mat_offset
  (lambda (matA matB h0 factor)
    (sdedr:offset-interface "material" matA matB "hlocal" h0 "factor" factor)
  )
)

; -------------------- 3. Build 3D FinFET Regions ---------------------
(sdegeo:set-default-boolean "ABA")
(create_trapzoid Xmin  0.0 0.0 Wfin Hfin Lsource FinAngle "Silicon" "R.source"   Rfin 0.0 1)
(create_trapzoid 0.0   0.0 0.0 Wfin Hfin Lgate   FinAngle "Silicon" "R.channel"  Rfin 0.0 1)
(create_trapzoid Lgate 0.0 0.0 Wfin Hfin Ldrain  FinAngle "Silicon" "R.drain"    Rfin 0.0 1)
(create_trapzoid Xmin  0.0 0.0 Wfin Zsti_bot Ltotal FinAngle "Silicon" "R.fin_bulk" 0.0 0.0 1)

(sdegeo:set-default-boolean "BAB")
(create_trapzoid 0.0 0.0 0.0
                 (+ Wfin (* 2.0 (/ Tox sin_theta)))
                 (+ Hfin Tox)
                 Lgate FinAngle "HfO2" "R.gox" (+ Rfin Tox) 0.0 1)
(sdegeo:create-cuboid (position Xmin Ymin 0.0)  (position Xmax Ymax Zsti_bot) "SiO2"    "R.STI")
(sdegeo:create-cuboid (position Xmin Ymin Zmin) (position Xmax Ymax Zsti_bot) "Silicon" "R.bulk")

; -------------------- 4. Bind Four Electrical Contacts ---------------
(bind_face_contact "source"    Xmin          0.0 (/ Hfin 2.0) 0.0 1.0 0.0)
(bind_face_contact "drain"     Xmax          0.0 (/ Hfin 2.0) 0.0 0.6 1.0)
(bind_face_contact "substrate" (/ Lgate 2.0) 0.0 Zmin         1.0 0.8 0.0)
(bind_box_gate_contact "gate"  0.0 Ymin 0.0 Lgate Ymax Zgate_top 1.0 0.0 0.0)

; -------------------- 5. Assign Region Doping Profiles ---------------
(add_const_doping "channel"  dopCh Nchannel "R.channel")
(add_const_doping "source"   dopSD Nsd      "R.source")
(add_const_doping "drain"    dopSD Nsd      "R.drain")
(add_const_doping "bulk"     dopCh Nbulk    "R.bulk")
(add_const_doping "fin_bulk" dopCh Nbulk    "R.fin_bulk")

; -------------------- 6. Mesh Refinement & Offsetting ----------------
; Global background mesh: small min size (0.5 nm) unlocks MaxTransDiff & STI MaxLenInt
(sdedr:define-refinement-window "W.Global" "Cuboid" (position -1 -1 -1) (position 1 1 1))
(sdedr:define-refinement-size   "R.Global" 0.025 0.012 0.030 0.0005 0.0005 0.0005)
(sdedr:define-refinement-function "R.Global" "MaxLenInt" "Silicon" "SiO2"    0.0008 1.4)
(sdedr:define-refinement-function "R.Global" "MaxLenInt" "Silicon" "Silicon" 0.0010 1.4 "DoubleSide")
(sdedr:define-refinement-function "R.Global" dopSD "MaxTransDiff" 1.0)
(sdedr:define-refinement-placement "P.Global" "R.Global" "W.Global")

; Active fin + S/D extension refinement box (resolves fillets & S/D X-spacing)
(add_box_refinement "fin_all" Xmin (- Yfin_l Tox) -0.004 Xmax (+ Yfin_r Tox) (+ Hfin Tox)
                    0.0025 0.0014 0.0020 0.0012 0.0007 0.0010)

; Tighter channel & gate-stack box (resolves gate contact surface & 3 nm curvature)
(add_box_refinement "channel_gate" -0.002 (- Yfin_l Tox) 0.0 (+ Lgate 0.002) (+ Yfin_r Tox) (+ Hfin Tox)
                    0.0018 0.0010 0.0015 0.0008 0.0005 0.0006)

; Conformal curved offsetting across all critical interfaces & outer contact surfaces
(if (= use_offset 1)
  (begin
    (sdedr:offset-global "hlocal" 0.0 "factor" 1.3 "maxlevel" 10)
    (sdedr:offset-block "material" "Silicon" "maxlevel" lvl_si)
    (sdedr:offset-block "material" "HfO2"    "maxlevel" lvl_ox)
    ; 1) Silicon <- HfO2 (channel/gate-oxide curved interface)
    (add_mat_offset "Silicon" "HfO2" h_si_gox f_si_gox)
    ; 2) Silicon <- Gas (source/drain fin corners, sidewalls & S/D contact faces)
    (add_mat_offset "Silicon" "Gas"  h_si_gas f_si_gas)
    ; 3) Silicon <- SiO2 (STI trench bottom interface)
    (add_mat_offset "Silicon" "SiO2" h_si_sti f_si_sti)
    ; 4) HfO2 <- Silicon & Gas (both inner channel interface & outer gate contact surface)
    (add_mat_offset "HfO2" "Silicon" h_ox_both f_ox_both)
    (add_mat_offset "HfO2" "Gas"     h_ox_both f_ox_both)
    (sde:build-mesh "-offset" outname)
  )
  (begin
    (sdedr:define-refinement-function "R.Global" "MaxLenInt" "Silicon" "HfO2" 0.0005 1.4 "DoubleSide")
    (sde:build-mesh outname)
  )
)
