-- Esquema de MySQL para Biblioteca Multibase (MySQL 8.0).
-- Docker Compose lo ejecuta solo la primera vez; en una instalación local:
--   mysql -u root -p -P 3307 -h 127.0.0.1 --default-character-set=utf8mb4 < db/mysql/init.sql
-- Borrado LÓGICO: cada tabla tiene "eliminado" y "eliminado_en"; las filas nunca se borran.

-- Indica que este archivo está en UTF-8 (sin esto los acentos se guardan mal: "GarcÃ­a").
SET NAMES utf8mb4;

CREATE DATABASE IF NOT EXISTS biblioteca_multibase CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE biblioteca_multibase;

CREATE TABLE IF NOT EXISTS autores (
  id_autor         INT AUTO_INCREMENT PRIMARY KEY,
  nombre           VARCHAR(100) NOT NULL,
  nacionalidad     VARCHAR(50)  NULL,
  fecha_nacimiento DATE         NULL,
  eliminado        TINYINT(1)   NOT NULL DEFAULT 0,
  eliminado_en     DATETIME     NULL
);

CREATE TABLE IF NOT EXISTS libros (
  id_libro     INT AUTO_INCREMENT PRIMARY KEY,
  titulo       VARCHAR(150)  NOT NULL,
  isbn         VARCHAR(20)   NULL UNIQUE,
  id_autor     INT           NOT NULL,
  anio         SMALLINT      NULL,
  precio       DECIMAL(10,2) NULL,
  disponible   TINYINT(1)    NOT NULL DEFAULT 1,
  eliminado    TINYINT(1)    NOT NULL DEFAULT 0,
  eliminado_en DATETIME      NULL,
  CONSTRAINT fk_libros_autores FOREIGN KEY (id_autor) REFERENCES autores (id_autor)
);

CREATE TABLE IF NOT EXISTS socios (
  id_socio     INT AUTO_INCREMENT PRIMARY KEY,
  nombre       VARCHAR(100) NOT NULL,
  correo       VARCHAR(120) NULL UNIQUE,
  telefono     VARCHAR(20)  NULL,
  fecha_alta   DATE         NOT NULL,
  eliminado    TINYINT(1)   NOT NULL DEFAULT 0,
  eliminado_en DATETIME     NULL
);

CREATE TABLE IF NOT EXISTS prestamos (
  id_prestamo      INT AUTO_INCREMENT PRIMARY KEY,
  id_libro         INT        NOT NULL,
  id_socio         INT        NOT NULL,
  fecha_prestamo   DATE       NOT NULL,
  fecha_devolucion DATE       NULL,
  eliminado        TINYINT(1) NOT NULL DEFAULT 0,
  eliminado_en     DATETIME   NULL,
  CONSTRAINT fk_prestamos_libros FOREIGN KEY (id_libro) REFERENCES libros (id_libro),
  CONSTRAINT fk_prestamos_socios FOREIGN KEY (id_socio) REFERENCES socios (id_socio)
);

-- Datos de ejemplo (solo si las tablas están vacías)
INSERT INTO autores (nombre, nacionalidad, fecha_nacimiento)
SELECT * FROM (SELECT 'Gabriel García Márquez' AS n, 'Colombiana' AS na, DATE '1927-03-06' AS f
               UNION ALL SELECT 'Elena Poniatowska', 'Mexicana', DATE '1932-05-19') t
WHERE NOT EXISTS (SELECT 1 FROM autores);

INSERT INTO libros (titulo, isbn, id_autor, anio, precio)
SELECT * FROM (SELECT 'Cien años de soledad' AS t, '9780307474728' AS i, 1 AS a, 1967 AS y, 350.00 AS p
               UNION ALL SELECT 'El amor en los tiempos del cólera', '9780307389732', 1, 1985, 320.00
               UNION ALL SELECT 'La noche de Tlatelolco', '9786074451511', 2, 1971, 280.00) t
WHERE NOT EXISTS (SELECT 1 FROM libros);

INSERT INTO socios (nombre, correo, telefono, fecha_alta)
SELECT * FROM (SELECT 'Ana Hernández' AS n, 'ana@example.com' AS c, '3121234567' AS t, DATE '2026-01-15' AS f
               UNION ALL SELECT 'Luis Pérez', 'luis@example.com', '3127654321', DATE '2026-02-03') t
WHERE NOT EXISTS (SELECT 1 FROM socios);
