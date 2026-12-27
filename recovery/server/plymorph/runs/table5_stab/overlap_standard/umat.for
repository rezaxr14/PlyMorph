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
      DOUBLE PRECISION Q(3,3),E(3),T(3),DF,DM,DS,DEN,
     1 E1,E2,G,NU,NU21,XT,XC,YT,YC,SS,P12P,P12M,P22M,
     2 FI,FF,RC,TC,A,B,C,FIBP,FIBM,MATP,MATM
      IF (NTENS.NE.3.OR.NSTATV.LT.11) THEN
         WRITE(7,*) 'UMAT requires plane stress and 11 SDVs'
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
      P12P=0.35D0
      P12M=0.30D0
      P22M=0.25D0
      NU21=NU*E2/E1
      DO I=1,3
         E(I)=STRAN(I)+DSTRAN(I)
      END DO
      FIBP=STATEV(1)
      FIBM=STATEV(2)
      MATP=STATEV(3)
      MATM=STATEV(4)
C     Freeze irreversible flags within the increment from old state.
      DF=0.D0
      DM=0.D0
      DS=(1-FIBP*0.999D0)*(1-FIBM*0.9D0)
     1 *(1-MATP*0.8D0)*(1-MATM*0.8D0)
      DO I=1,4
         STATEV(I+7)=STATEV(I+7)+DTIME/(0.0005D0+DTIME)
     1     *(STATEV(I)-STATEV(I+7))
      END DO
      CALL PLYQ(PROPS,E,STATEV(8),STATEV(9),
     1 STATEV(10),STATEV(11),Q)
      DO I=1,3
         T(I)=0.D0
         DO J=1,3
            T(I)=T(I)+Q(I,J)*E(J)
         END DO
      END DO
      FF=MAX(T(1)/XT,T(1)/XC)
      RC=SS*P22M/P12M
      TC=SS*SQRT(1+2*P22M)
      IF (T(2).GE.0) THEN
         FI=SQRT((T(3)/SS)**2+
     1    (1-P12P*YT/SS)**2*(T(2)/YT)**2)+P12P*T(2)/SS
         IMODE=1
      ELSE IF (ABS(T(2))*TC.LE.ABS(T(3))*RC) THEN
         FI=(SQRT(T(3)**2+(P12M*T(2))**2)+P12M*T(2))/SS
         IMODE=2
      ELSE
         FI=((T(3)/(2*(1+P22M)*SS))**2+(T(2)/YC)**2)
     1     *ABS(YC)/ABS(T(2))
         IMODE=3
      END IF
      IF (FF.GE.1.D0) THEN
         IF (T(1).GE.0) THEN
            FIBP=1.D0
         ELSE
            FIBM=1.D0
         END IF
      END IF
      IF (FI.GE.1.D0) THEN
         IF (IMODE.EQ.1) THEN
            MATP=1.D0
         ELSE
            MATM=1.D0
         END IF
      END IF
      STATEV(1)=FIBP
      STATEV(2)=FIBM
      STATEV(3)=MATP
      STATEV(4)=MATM
      STATEV(5)=FF
      STATEV(6)=FI
      STATEV(7)=IMODE
C     Lag damage stress and tangent until the next increment.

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
      RPL=0.D0
      DRPLDT=0.D0
      RETURN
      END

      SUBROUTINE PLYQ(PROPS,E,FP,FC,MP,MC,Q)
      INCLUDE 'ABA_PARAM.INC'
      DOUBLE PRECISION PROPS(*),E(3),FP,FC,MP,MC,Q(3,3),
     1 E1,E2,NU,G,DF,DM,DS,DEN,S1,S2
      LOGICAL TF,TM,NF,NM
      E1=PROPS(1)
      E2=PROPS(2)
      NU=PROPS(3)
      G=PROPS(4)
      TF=(E1*E(1)+NU*E2*E(2)).GE.0.D0
      TM=(NU*E2*E(1)+E2*E(2)).GE.0.D0
      DS=(1-FP*0.999D0)*(1-FC*0.9D0)
     1 *(1-MP*0.8D0)*(1-MC*0.8D0)
      DO K=1,8
         DF=0.D0
         DM=0.D0
         IF (TF) DF=FP*0.999D0
         IF (.NOT.TF) DF=FC*0.9D0
         IF (TM) DM=MP*0.8D0
         IF (.NOT.TM) DM=MC*0.8D0
         DEN=1-(1-DF)*(1-DM)*NU*NU*E2/E1
         Q(1,1)=(1-DF)*E1/DEN
         Q(2,2)=(1-DM)*E2/DEN
         Q(1,2)=(1-DF)*(1-DM)*NU*E2/DEN
         Q(2,1)=Q(1,2)
         Q(1,3)=0.D0
         Q(2,3)=0.D0
         Q(3,1)=0.D0
         Q(3,2)=0.D0
         Q(3,3)=DS*G
         S1=Q(1,1)*E(1)+Q(1,2)*E(2)
         S2=Q(2,1)*E(1)+Q(2,2)*E(2)
         NF=S1.GE.0.D0
         NM=S2.GE.0.D0
         IF ((TF.EQV.NF).AND.(TM.EQV.NM)) EXIT
         TF=NF
         TM=NM
      END DO
      IF (K.GT.8) THEN
         WRITE(7,*) 'PLYQ stress-sign iteration failed',E
         CALL XIT
      END IF
      RETURN
      END
