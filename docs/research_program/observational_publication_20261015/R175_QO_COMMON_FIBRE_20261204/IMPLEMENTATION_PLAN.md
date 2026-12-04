# Q/O Common-Fibre Implementation Plan

Goal: runnable exactgeometry and five-map cross-analysis, with operator-boundedpairednoiseexperiment and auditready results.
Architecture: one pure tensorgeometry module, one sourceprocessing/analysisrunner, focused tests, generatedJSON/CSV/figures inR175. Reuse old harmonicbridge and real_design, notR165–R174code. Python/NumPy/SciPy/astropy/healpy alreadyinstalled.
Spec: RESEARCH_CONTRACT.md and MULTI_FIBRE_THEORY.md.

C1–C4: baseline recorded; newpaths disjointfrom15dirtyand323untrackedentries. Onewriterexistingcheckout. ≤8cores;BLAS1. New scientificfeature; noAPIreplacement. Primary estimator is a defined released-map pixelregression carrier, not an assertedunbiasedtrueSky reconstruction.

Task1: scripts/r175/qo_fibre.py. APIs adjoint(Q,w), split(Q,O), mixed_operator(P,Q), gram_completion(Q,v,S), scatter(Q,Os), projector_distance(P,Q). Reject nonfinite/nonSTF/zeroQ, preserve undefinedzeroscatter. Test against independentorthonormalSTFbasis andknownwitnesses, realrotationcovariance, sharpκ, conflictingpairwiseGram, fixedQcommonnoisecancellation.
Task2: scripts/r175/run_joint.py. Read5namedFITS, K→microKandmK→microK, NESTEDblockreduce64/128. StrictintersectionofPlanckcommonandWMAPKQ75coarsemasks. Same simultaneousrealY fitell0..5/8/12, retain2/3+metadata. Primary64/L5; fixedgrid sensitivities128/L5,64/L8,128/L8,128/L12. Rawbeamcarrierprimary; releasedlowellbeamrescaling sensitivity explicitlylimited. QRoracleversusnormal-equationfit forprimary. Invalidpixel groups excludedcommonly. Noextra observationalfiles.
Task3: cross-productjointgeometry. Equalweights descriptive, all5Qreferences, pairwisetotal/visible/hiddenpower, commonGram, shape-normalizedvariant, 2048SO3 rotationsfixedseed geometricbenchmark, exactfullcarrierdistance, power-tensoraxisbaseline. Zero-scatter unavailable. No independentlikelihoodmultiplication.
Task4: historicalFFP300. Use currentdonor_load_sources, matchIDs00000–00299, currentproject_carrierfromorthonormalrealrows. Compute noisy-minus-clean O, fixedobservedQvsper-realizationclean/noisyQ sensitivity, noisingeffectschi. Neverusethepoolasnewmaskedestimator'slaw.
Task5: C6–C8. Runmeaningfultests beforedata, thenactualfive-mapfits. Syntheticbandlimitedinjectionverifiespipeline normalization/fit, notselectioncalibration. Ref/resolution/L/beam sensitivity; accurateenvironment/source identities. Keepfallback/errors and quantitativechanges.
Task6: C9–C10. Oneindependentfreshreview ofactualproof+implementation+results; upto5evidence-drivenrevisionsonlywithinuserbound; resolvespecificdefects. Produceexecutedstageledger, scientificdecision, figures/tables, copyablehandoff. Stageonlynewpaths; commit/pushactivebranchafterverifiedreview; no mainmerge. Do notduplicateunchangedlegacytests.

Review focus: harmonicnormalization andsine signs; commonQvspermapQ; endogenousQ/noiseblockassumptions; cutskymodeleakageandhistoricaloperator mismatch; same-skypseudoreplication andprojectionidentity overclaims.
Redsignal: newAPI absentatbaseline; meaningfulfailingtest import expected. Alternative tensororacle andsyntheticinjectionwilltestbehavior,notjustimport.
