      PROGRAM SHEAR
      IMPLICIT REAL*8 (A-H,O-Z)
      DIMENSION ST(3),SV(16),DD(3,3),DT(3),DR(3),E(3),DE(3),
     1 TIME(2),PRE(1),DP(1),P(14),XYZ(3),ROT(3,3),JSTEP(4)
      CHARACTER*80 NAME
      DATA P /130000.D0,9000.D0,0.34D0,4250.D0,2330.D0,
     1 -1500.D0,47.D0,-235.D0,79.D0,81.5D0,106.3D0,
     2 0.277D0,0.5D0,0.788D0/
      DO J=1,3
         ELEN=0.25D0*J
         SV=0.D0
         E=0.D0
         DE=0.D0
         WORK=0.D0
         SOLD=0.D0
         RATIO=2.D0*P(4)*P(14)/(ELEN*P(9)**2)
         DO N=1,20000
            F=1.01D0*RATIO*DBLE(N)/20000.D0
            DE(3)=F*P(9)/P(4)-E(3)
            DOLD=SV(3)
            CALL UMAT(ST,SV,DD,SSE,SPD,SCD,RPL,DT,DR,DRDT,
     1       E,DE,TIME,1.D0,0.D0,0.D0,PRE,DP,NAME,2,1,3,16,
     2       P,14,XYZ,ROT,PN,ELEN,ROT,ROT,1,1,1,1,JSTEP,N)
            IF (SV(3).LT.DOLD) STOP 2
            WORK=WORK+0.5D0*(SOLD+ST(3))*DE(3)
            SOLD=ST(3)
            E=E+DE
         END DO
         DISS=(WORK-SSE)*ELEN
         WRITE(*,*) ELEN,DISS,SV(11)
         IF (ABS(DISS/P(14)-1.D0).GT.1.D-4) STOP 3
         IF (ABS(SV(11)-RATIO).GT.1.D-9) STOP 4
      END DO
      END
      SUBROUTINE XIT
      STOP 1
      END
