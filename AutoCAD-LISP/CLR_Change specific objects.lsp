;;; ===========================================================================
;;; CLR.lsp  -  Recolor SELECTED objects only
;;;
;;; Command : CLR
;;; Function: Forces the colour of the objects you select (pick, window or
;;;           crossing) - nothing else in the drawing is touched.
;;;
;;;   * Sets ACI colour / ByLayer / ByBlock and clears True Colour overrides
;;;   * Removes hatch background fill colour
;;;   * Strips inline MText / attribute colour codes (\C1;  \c16777215;)
;;;   * Block references: recolours the reference and its attributes
;;;
;;;   Optional (asked at the prompt, both default to NO):
;;;   * Block contents  - also recolours the block DEFINITION(S) of the
;;;                       selected blocks (this changes ALL copies of them)
;;;   * Layer colours   - sets the colour of the layers used by the selection
;;;                       (this changes other objects on those layers)
;;;
;;; Tip: you can pre-select objects before typing CLR.
;;; ===========================================================================

(vl-load-com)

;;; --------------------------------------------------------------------------
;;; Helpers (global, prefixed with clr: to avoid name clashes)
;;; --------------------------------------------------------------------------

;; Remove inline colour codes like \C1; or \c16777215; from a string
(defun clr:strip (str / pos up en code)
  (setq pos 0)
  (while (and (setq up (strcase str))
              (setq pos (vl-string-search "\\C" up pos)))
    (if (and (setq en (vl-string-search ";" str pos))
             (> (- en pos 2) 0)
             (setq code (substr str (+ pos 3) (- en pos 2)))
             (vl-every '(lambda (c) (<= 48 c 57)) (vl-string->list code)))
      (setq str (strcat (substr str 1 pos) (substr str (+ en 2))))
      (setq pos (1+ pos))
    )
  )
  str
)

;; Remove hatch background colour (DXF 63 / 421)
(defun clr:hatchbg (obj / ed)
  (if (= (vla-get-objectname obj) "AcDbHatch")
    (vl-catch-all-apply
      '(lambda ()
         (setq ed (entget (vlax-vla-object->ename obj)))
         (entmod (vl-remove-if '(lambda (x) (member (car x) '(63 421))) ed))
       )
    )
  )
)

;; Force colour on one object. Returns T on success.
(defun clr:color (obj val / res tc txt new oname)
  (setq res
    (vl-catch-all-apply
      '(lambda ()
         (setq oname (vla-get-objectname obj))
         (clr:hatchbg obj)

         ;; clear True Colour override
         (if (vlax-property-available-p obj 'TrueColor)
           (progn
             (setq tc (vla-get-truecolor obj))
             (vla-put-colorindex tc val)
             (vla-put-truecolor obj tc)
           )
         )
         (vla-put-color obj val)

         ;; strip inline colour codes (MText + attributes only)
         (if (member oname '("AcDbMText" "AcDbAttribute" "AcDbAttributeDefinition"))
           (progn
             (setq txt (vla-get-textstring obj))
             (if (and txt (vl-string-search "\\" txt))
               (progn
                 (setq new (clr:strip txt))
                 (if (/= new txt) (vla-put-textstring obj new))
               )
             )
           )
         )
       )
    )
  )
  (not (vl-catch-all-error-p res))
)

;; Recolour a block definition (recursive into nested blocks)
;; *clr-done* holds names already processed
(defun clr:blockdef (blocks bname val / blk)
  (if (and bname
           (not (member (strcase bname) *clr-done*))
           (not (wcmatch bname "*|*")))
    (progn
      (setq *clr-done* (cons (strcase bname) *clr-done*))
      (if (and (setq blk (vl-catch-all-apply 'vla-item (list blocks bname)))
               (not (vl-catch-all-error-p blk))
               (= :vlax-false (vla-get-isxref blk)))
        (vlax-for sub blk
          (if (clr:color sub val) (setq *clr-count* (1+ *clr-count*)))
          (if (= (vla-get-objectname sub) "AcDbBlockReference")
            (progn
              (clr:attribs sub val)
              (clr:blockdef blocks (vla-get-name sub) val)
            )
          )
        )
      )
    )
  )
)

;; Recolour attributes of a block reference
(defun clr:attribs (ref val / atts)
  (if (= (vla-get-hasattributes ref) :vlax-true)
    (if (not (vl-catch-all-error-p
               (setq atts (vl-catch-all-apply 'vlax-invoke (list ref 'GetAttributes)))))
      (foreach a atts
        (if (clr:color a val) (setq *clr-count* (1+ *clr-count*)))
      )
    )
  )
)

;; Ask Yes/No with default No
(defun clr:yesno (msg / r)
  (initget "Yes No")
  (setq r (getkword (strcat "\n" msg " [Yes/No] <No>: ")))
  (= r "Yes")
)

;;; --------------------------------------------------------------------------
;;; Main command
;;; --------------------------------------------------------------------------
(defun c:CLR ( / *error* doc ss i en obj oname colInput colVal cIdx
                 doBlocks doLayers layers lyrNames lyr lyrObj tc blocks
                 blkNames bn failed)

  (defun *error* (msg)
    (if (and msg (not (wcmatch (strcase msg t) "*break*,*cancel*,*exit*")))
      (princ (strcat "\nError: " msg))
    )
    (if doc (vl-catch-all-apply 'vla-endundomark (list doc)))
    (setq *clr-done* nil)
    (princ)
  )

  (setq doc (vla-get-activedocument (vlax-get-acad-object)))

  ;; ---- 1. Selection: use pre-selected objects, otherwise ask --------------
  (setq ss (ssget "_I"))
  (if (not ss)
    (progn
      (princ "\nSelect objects or window/crossing the area to recolor: ")
      (setq ss (ssget))
    )
  )

  (if (not ss)
    (princ "\nNothing selected. Command cancelled.")
    (progn
      (princ (strcat "\n" (itoa (sslength ss)) " object(s) selected."))

      ;; ---- 2. Colour input ------------------------------------------------
      (initget "ByLayer ByBlock")
      (setq colInput
        (getstring "\nEnter target colour (0-256, ByLayer, ByBlock) <ByLayer>: "))
      (if (= colInput "") (setq colInput "ByLayer"))

      (cond
        ((= (strcase colInput) "BYLAYER") (setq colVal 256))
        ((= (strcase colInput) "BYBLOCK") (setq colVal 0))
        ((and (setq cIdx (read colInput)) (numberp cIdx) (= (type cIdx) 'INT)
              (<= 0 cIdx 256))
         (setq colVal cIdx))
        (t (setq colVal nil))
      )

      (if (null colVal)
        (princ "\nInvalid colour specified. Command aborted.")
        (progn
          ;; ---- 3. Options -------------------------------------------------
          (setq doBlocks
            (clr:yesno "Also recolor block CONTENTS? (affects ALL copies of selected blocks)"))
          (setq doLayers
            (clr:yesno "Also set colour of the LAYERS used by the selection?"))

          (vla-startundomark doc)
          (setq *clr-count* 0
                *clr-done*  nil
                failed      0
                lyrNames    nil
                blkNames    nil
                blocks      (vla-get-blocks doc))

          ;; ---- 4. Process selected objects --------------------------------
          (setq i 0)
          (repeat (sslength ss)
            (setq en  (ssname ss i)
                  obj (vlax-ename->vla-object en)
                  i   (1+ i))

            (if (clr:color obj colVal)
              (setq *clr-count* (1+ *clr-count*))
              (setq failed (1+ failed))
            )

            ;; remember layer
            (if (not (member (vla-get-layer obj) lyrNames))
              (setq lyrNames (cons (vla-get-layer obj) lyrNames))
            )

            ;; block references
            (if (= (vla-get-objectname obj) "AcDbBlockReference")
              (progn
                (clr:attribs obj colVal)
                (if doBlocks
                  (progn
                    (clr:blockdef blocks (vla-get-name obj) colVal)
                    (if (not (member (vla-get-name obj) blkNames))
                      (setq blkNames (cons (vla-get-name obj) blkNames))
                    )
                  )
                )
              )
            )
          )

          ;; ---- 5. Layers of the selection (optional) ----------------------
          (if doLayers
            (progn
              (setq layers (vla-get-layers doc))
              (foreach ln lyrNames
                (if (not (wcmatch ln "*|*"))
                  (vl-catch-all-apply
                    '(lambda ()
                       (setq lyrObj (vla-item layers ln))
                       (if (vlax-property-available-p lyrObj 'TrueColor)
                         (progn
                           (setq tc (vla-get-truecolor lyrObj))
                           (vla-put-colorindex tc (if (member colVal '(0 256)) 7 colVal))
                           (vla-put-truecolor lyrObj tc)
                         )
                       )
                       (vla-put-color lyrObj (if (member colVal '(0 256)) 7 colVal))
                     )
                  )
                )
              )
              (if (member colVal '(0 256))
                (princ "\nNote: layers cannot be ByLayer/ByBlock - set to colour 7 instead.")
              )
            )
          )

          ;; ---- 6. Sync attributes of edited block definitions -------------
          (if (and doBlocks blkNames)
            (progn
              (setvar "CMDECHO" 0)
              (foreach bn blkNames
                (if (not (wcmatch bn "`**"))
                  (vl-catch-all-apply
                    '(lambda () (command "_.attsync" "_name" bn)))
                )
              )
              (setvar "CMDECHO" 1)
            )
          )

          ;; ---- 7. Finish --------------------------------------------------
          (vla-regen doc acAllViewports)
          (vla-endundomark doc)
          (princ (strcat "\nDone. " (itoa *clr-count*) " object(s) set to colour: "
                         (vl-princ-to-string colInput)
                         (if (> failed 0)
                           (strcat "  (" (itoa failed) " could not be modified)")
                           "")))
          (setq *clr-done* nil)
        )
      )
    )
  )
  (princ)
)

(princ "\nCLR loaded. Type CLR, then select the objects/area to recolor.")
(princ)
