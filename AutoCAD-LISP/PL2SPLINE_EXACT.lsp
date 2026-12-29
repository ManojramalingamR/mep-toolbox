;;; ===========================================================
;;; PL2SPLINE_EXACT.LSP
;;; Converts LWPOLYLINE / POLYLINE entities into SPLINE entities
;;; WITHOUT changing the shape.
;;;
;;; Method:
;;;   - Builds a DEGREE-1 (linear) B-spline via entmake.
;;;   - Control points = original vertices, so straight segments
;;;     stay perfectly straight (no bulging like fit-point splines).
;;;   - Arc segments (bulges) are subdivided into many short
;;;     straight sub-segments so the curve is reproduced to a
;;;     tolerance you set (default very tight).
;;;
;;; Usage:
;;;   1. APPLOAD this file.
;;;   2. Type: PL2SPLINE
;;;   3. Select polyline(s).
;;; ===========================================================

(defun c:PL2SPLINE ( / ss i ent obj ename etype pts closedFlag
                       delOld arcSegDeg n j p1 p2 bulge
                       cpts numCtrl deg numKnots klist
                       entlist)

  (setq delOld T)        ;; T = delete original polyline after conversion
  (setq arcSegDeg 3.0)   ;; max angle (degrees) per sub-segment on arcs
                          ;; smaller = closer to true arc shape

  (prompt "\nSelect polyline(s) to convert to shape-preserving spline: ")
  (setq ss (ssget '((0 . "LWPOLYLINE,POLYLINE"))))

  (if (not ss)
    (prompt "\nNo polylines selected.")
    (progn
      (setq i 0)
      (while (< i (sslength ss))
        (setq ename (ssname ss i))
        (setq etype (cdr (assoc 0 (entget ename))))
        (setq obj (vlax-ename->vla-object ename))
        (setq closedFlag (vlax-get obj 'Closed))
        (setq pts '())

        ;; ---- Collect vertices + bulges, subdividing arcs ----
        (cond
          ((= etype "LWPOLYLINE")
           (setq n (vlax-curve-getEndParam obj))
           (setq numVerts (fix (1+ n)))
           (setq j 0)
           (while (< j (if (= closedFlag :vlax-true) numVerts (1- numVerts)))
             (setq p1 (vlax-curve-getPointAtParam obj j))
             (setq nextIdx (if (= (1+ j) numVerts) 0 (1+ j)))
             (setq p2 (vlax-curve-getPointAtParam obj nextIdx))
             (setq bulge (vla-getBulge obj j))
             (setq pts (append pts (list p1)))
             (if (/= bulge 0.0)
               (progn
                 ;; Subdivide the arc segment between p1 and p2
                 (setq incAng (abs (* 4 (atan bulge))))
                 (setq segCount (max 1 (fix (/ (* incAng (/ 180.0 pi)) arcSegDeg))))
                 (setq radiusPts (arc-subdivide p1 p2 bulge segCount))
                 (setq pts (append pts radiusPts))
               )
             )
             (setq j (1+ j))
           )
           (if (/= closedFlag :vlax-true)
             (setq pts (append pts (list (vlax-curve-getPointAtParam obj (1- numVerts)))))
           )
          )
          (T
           ;; Old-style POLYLINE - bulges via VERTEX group 42, arcs approximated similarly
           (setq vent (entnext ename))
           (setq vlist '())
           (while (and vent (= (cdr (assoc 0 (entget vent))) "VERTEX"))
             (setq vdata (entget vent))
             (setq vlist (append vlist (list vdata)))
             (setq vent (entnext vent))
           )
           (setq numVerts (length vlist))
           (setq j 0)
           (while (< j (if (= closedFlag :vlax-true) numVerts (1- numVerts)))
             (setq v1 (nth j vlist))
             (setq nextIdx (if (= (1+ j) numVerts) 0 (1+ j)))
             (setq v2 (nth nextIdx vlist))
             (setq p1 (cdr (assoc 10 v1)))
             (setq p2 (cdr (assoc 10 v2)))
             (setq bulge (cdr (assoc 42 v1)))
             (if (not bulge) (setq bulge 0.0))
             (setq pts (append pts (list p1)))
             (if (/= bulge 0.0)
               (progn
                 (setq incAng (abs (* 4 (atan bulge))))
                 (setq segCount (max 1 (fix (/ (* incAng (/ 180.0 pi)) arcSegDeg))))
                 (setq radiusPts (arc-subdivide p1 p2 bulge segCount))
                 (setq pts (append pts radiusPts))
               )
             )
             (setq j (1+ j))
           )
           (if (/= closedFlag :vlax-true)
             (setq pts (append pts (list (cdr (assoc 10 (nth (1- numVerts) vlist))))))
           )
          )
        )

        ;; ---- Build degree-1 spline via entmake ----
        (if (>= (length pts) 2)
          (progn
            (setq deg 1)
            (setq numCtrl (length pts))
            (setq numKnots (+ numCtrl deg 1))
            (setq klist '())
            ;; clamped linear knot vector: 0,0,1,2,...,n-2,n-1,n-1
            (setq klist (list 0.0 0.0))
            (setq kv 1.0)
            (repeat (- numCtrl 2)
              (setq klist (append klist (list kv)))
              (setq kv (1+ kv))
            )
            (setq klist (append klist (list kv kv)))

            (setq entlist
              (list
                '(0 . "SPLINE")
                (cons 8 (cdr (assoc 8 (entget ename)))) ;; keep same layer
                '(100 . "AcDbEntity")
                '(100 . "AcDbSpline")
                '(210 0.0 0.0 1.0)
                (cons 70 (if (= closedFlag :vlax-true) 9 8)) ;; 8=planar,+1 closed
                (cons 71 deg)
                (cons 72 numKnots)
                (cons 73 numCtrl)
                (cons 74 0)
                '(42 . 1.0e-7)
                '(43 . 1.0e-7)
              )
            )
            (foreach k klist
              (setq entlist (append entlist (list (cons 40 k))))
            )
            (foreach p pts
              (setq entlist (append entlist (list (cons 10 p))))
            )

            (entmake entlist)
            (if delOld (entdel ename))
          )
          (prompt "\nSkipped an entity with insufficient vertices.")
        )
        (setq i (1+ i))
      )
      (prompt "\nConversion complete. Shape preserved (straight segments exact; arcs subdivided to tolerance).")
    )
  )
  (princ)
)

;;; Helper: subdivide a bulge (arc) segment between p1 and p2 into
;;; 'segs' intermediate points (excludes p1 itself, includes points up to but excluding p2)
(defun arc-subdivide (p1 p2 bulge segs / dx dy chord incAng radius
                        cx cy startAng ang result pt sgn)
  (setq dx (- (car p2) (car p1)))
  (setq dy (- (cadr p2) (cadr p1)))
  (setq chord (sqrt (+ (* dx dx) (* dy dy))))
  (setq incAng (* 4 (atan bulge)))
  (setq sgn (if (< bulge 0) -1 1))
  (setq radius (/ chord (* 2 (sin (/ (abs incAng) 2)))))
  ;; find center of arc
  (setq midx (/ (+ (car p1) (car p2)) 2.0))
  (setq midy (/ (+ (cadr p1) (cadr p2)) 2.0))
  (setq perpAng (+ (atan dy dx) (* sgn (/ pi 2))))
  (setq h (* sgn (sqrt (max 0.0 (- (* radius radius) (* (/ chord 2.0) (/ chord 2.0)))))))
  (setq cx (+ midx (* h (cos perpAng))))
  (setq cy (+ midy (* h (sin perpAng))))
  (setq startAng (atan (- (cadr p1) cy) (- (car p1) cx)))
  (setq result '())
  (setq stepAng (/ incAng (1+ segs)))
  (setq k 1)
  (repeat segs
    (setq ang (+ startAng (* stepAng k)))
    (setq pt (list (+ cx (* radius (cos ang))) (+ cy (* radius (sin ang))) (caddr p1)))
    (setq result (append result (list pt)))
    (setq k (1+ k))
  )
  result
)

(princ "\nPL2SPLINE_EXACT loaded. Type PL2SPLINE to run.")
(princ)
