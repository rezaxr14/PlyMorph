      SUBROUTINE UMAT(STRESS,STATEV,DDSDDE,SSE,SPD,SCD,
     1 RPL,DDSDDT,DRPLDE,DRPLDT,STRAN,DSTRAN,TIME,DTIME,
     2 TEMP,DTEMP,PREDEF,DPRED,CMNAME,NDI,NSHR,NTENS,
     3 NSTATV,PROPS,NPROPS,COORDS,DROT,PNEWDT,CELENT,
     4 DFGRD0,DFGRD1,NOEL,NPT,LAYER,KSPT,JSTEP,KINC)
      INCLUDE 'ABA_PARAM.INC'
      CHARACTER*80 CMNAME
      DIMENSION STRESS(NTENS),STATEV(NSTATV),DDSDDE(NTENS,NTENS),
     1 DDSDDT(NTENS),DRPLDE(NTENS),STRAN(NTENS),DSTRAN(NTENS),
     2 TIME(2),PREDEF(*),DPRED(*),PROPS(NPROPS),COORDS(3),
     3 DROT(3,3),DFGRD0(3,3),DFGRD1(3,3),JSTEP(4)
      DOUBLE PRECISION Q(3,3),E(3),T(3),KVAL(4),D(4),R(4),
     1 E1,E2,NU,G,XT,XC,YT,YC,SS,DEN,DF,DM,DS,W,FI,FF,
     2 P12P,P12M,P22M,RC,TC,FIALL,FFALL,WF,WM
      IF (NTENS.NE.3.OR.NSTATV.LT.16.OR.NPROPS.LT.14) THEN
         WRITE(7,*) 'Energy UMAT requires plane stress, 16 SDVs',
     1              ' and 14 properties'
         CALL XIT
      END IF
      E1=PROPS(1)
      E2=PROPS(2)
      NU=PROPS(3)
      G=PROPS(4)
      XT=PROPS(5)
      XC=PROPS(6)
      YT=PROPS(7)
      YC=PROPS(8)
      SS=PROPS(9)
      IF (CELENT.LE.0.D0.OR.MINVAL(PROPS(10:14)).LE.0.D0) THEN
         WRITE(7,*) 'Invalid length or fracture energy',NOEL,NPT
         CALL XIT
      END IF
      P12P=0.35D0
      P12M=0.30D0
      P22M=0.25D0
      DO I=1,3
         E(I)=STRAN(I)+DSTRAN(I)
      END DO
C     Undamaged effective stress for initiation and energy at onset.
      DEN=1.D0-NU*NU*E2/E1
      Q(1,1)=E1/DEN
      Q(2,2)=E2/DEN
      Q(1,2)=NU*E2/DEN
      Q(2,1)=Q(1,2)
      Q(1,3)=0.D0
      Q(2,3)=0.D0
      Q(3,1)=0.D0
      Q(3,2)=0.D0
      Q(3,3)=G
      W=0.D0
      DO I=1,3
         T(I)=0.D0
         DO J=1,3
            T(I)=T(I)+Q(I,J)*E(J)
         END DO
         W=W+0.5D0*T(I)*E(I)
      END DO
      DO I=1,4
         D(I)=STATEV(I)
         KVAL(I)=STATEV(4+I)
         R(I)=STATEV(8+I)
      END DO
      FFALL=MAX(T(1)/XT,T(1)/XC)
      WF=0.5D0*(T(1)**2/Q(1,1)+T(3)**2/G)
      FIALL=0.D0
      IM=1
      IF (T(1).LT.0.D0) IM=2
      CALL ELAW(IM,FFALL,WF,CELENT,PROPS,D,KVAL,R,NOEL,NPT)
      RC=SS*P22M/P12M
      TC=SS*SQRT(1.D0+2.D0*P22M)
      IF (T(2).GE.0.D0) THEN
         FI=SQRT((T(3)/SS)**2+
     1    (1.D0-P12P*YT/SS)**2*(T(2)/YT)**2)+P12P*T(2)/SS
         IM=3
      ELSE IF (ABS(T(2))*TC.LE.ABS(T(3))*RC) THEN
         FI=(SQRT(T(3)**2+(P12M*T(2))**2)+P12M*T(2))/SS
         IM=4
      ELSE
         FI=((T(3)/(2.D0*(1.D0+P22M)*SS))**2+
     1      (T(2)/YC)**2)*ABS(YC)/ABS(T(2))
         IM=4
      END IF
      FIALL=FI
C     Matrix opening/shear linear energy interaction at initiation.
C     Use the original compressive assumption for the negative branch.
C     ELAW divides G_normal by this scaled driving energy.
      WM=0.5D0*(T(2)**2/Q(2,2)+
     1    T(3)**2/G*PROPS(9+IM)/PROPS(14))
      CALL ELAW(IM,FIALL,WM,CELENT,PROPS,D,KVAL,R,NOEL,NPT)
      DO I=1,4
         STATEV(I)=D(I)
         STATEV(4+I)=KVAL(I)
         STATEV(8+I)=R(I)
      END DO
      STATEV(13)=FFALL
      STATEV(14)=FIALL
      STATEV(15)=DBLE(IM)
C     Residual stiffness avoids singularity. Secant tangent.
      DF=MAX(D(1),D(2))
      DM=MAX(D(3),D(4))
      DS=(1.D0-DF)*(1.D0-DM)
      DEN=1.D0-(1.D0-DF)*(1.D0-DM)*NU*NU*E2/E1
      Q(1,1)=(1.D0-DF)*E1/DEN
      Q(2,2)=(1.D0-DM)*E2/DEN
      Q(1,2)=(1.D0-DF)*(1.D0-DM)*NU*E2/DEN
      Q(2,1)=Q(1,2)
      Q(3,3)=DS*G
      SSE=0.D0
      DO I=1,3
         STRESS(I)=0.D0
         DO J=1,3
            DDSDDE(I,J)=Q(I,J)
            STRESS(I)=STRESS(I)+Q(I,J)*E(J)
         END DO
         SSE=SSE+0.5D0*STRESS(I)*E(I)
         DDSDDT(I)=0.D0
         DRPLDE(I)=0.D0
      END DO
C     SDV16 reserved, no dissipation output claimed for mixed modes.
      STATEV(16)=0.D0
      RPL=0.D0
      DRPLDT=0.D0
      RETURN
      END

      SUBROUTINE ELAW(M,FI,W,L,PROPS,D,KVAL,R,NOEL,NPT)
      INCLUDE 'ABA_PARAM.INC'
      DOUBLE PRECISION FI,W,L,PROPS(*),D(4),KVAL(4),R(4),RR,K
      IF (FI.LE.0.D0) RETURN
      IF (FI.GE.1.D0.AND.R(M).EQ.0.D0) THEN
C        W/FI**2 is the scaled onset energy on this loading ray.
         RR=PROPS(9+M)*FI**2/(L*W)
         IF (RR.LE.1.D0) THEN
            WRITE(7,*) 'Inadmissible fracture energy: element ',
     1       NOEL,' point ',NPT,' mode ',M,' length ',L,' ratio ',RR
            CALL XIT
         END IF
         R(M)=RR
      END IF
      KVAL(M)=MAX(KVAL(M),FI)
      IF (R(M).GT.1.D0) THEN
         RR=R(M)
         K=MIN(KVAL(M),RR)
         IF (K.GT.1.D0) THEN
            D(M)=MAX(D(M),MIN(0.999999D0,
     1       1.D0-(RR-K)/(K*(RR-1.D0))))
         END IF
      END IF
      RETURN
      END
