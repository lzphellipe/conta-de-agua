      *----------------------------------------------------------------*
      * DCLGEN TABLE(AGU.AGU_LIGACAO)                                  *
      *----------------------------------------------------------------*
           EXEC SQL DECLARE AGU.AGU_LIGACAO TABLE
           ( NR_LIGACAO           INTEGER NOT NULL,
             NM_CLIENTE           CHAR(40) NOT NULL,
             CD_CATEGORIA         CHAR(1) NOT NULL,
             CD_SITUACAO          CHAR(1) NOT NULL,
             IN_ESGOTO            CHAR(1) NOT NULL,
             NR_ULT_LEITURA       INTEGER NOT NULL,
             DT_ULT_LEITURA       DATE NOT NULL
           ) END-EXEC.
       01  DCL-LIGACAO.
           10  LIG-LIGACAO             PIC S9(9)      COMP.
           10  LIG-CLIENTE             PIC X(40).
           10  LIG-CATEGORIA           PIC X(01).
           10  LIG-SITUACAO            PIC X(01).
           10  LIG-ESGOTO              PIC X(01).
           10  LIG-ULT-LEITURA         PIC S9(9)      COMP.
           10  LIG-DT-LEITURA          PIC X(10).
