
CREATE DATABASE IF NOT EXISTS biblioteca_unamba
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE biblioteca_unamba;

-- 1. ESCUELAS PROFESIONALES
CREATE TABLE escuela_profesional (
    id_escuela INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL UNIQUE,
    estado BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;

-- 2. USUARIOS (foto guardada directamente como LONGBLOB)
CREATE TABLE usuario (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    codigo_estudiante CHAR(6) UNIQUE,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    correo VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    id_escuela INT NULL,
    rol ENUM('ESTUDIANTE', 'BIBLIOTECARIO') NOT NULL DEFAULT 'ESTUDIANTE',
    foto_registro LONGBLOB NULL,
    estado ENUM('ACTIVO', 'INACTIVO') NOT NULL DEFAULT 'ACTIVO',
    fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_usuario_codigo_estudiante CHECK (
        (codigo_estudiante IS NULL OR codigo_estudiante REGEXP '^[0-9]{6}$')
        AND (rol <> 'ESTUDIANTE' OR codigo_estudiante IS NOT NULL)
    ),
    CONSTRAINT fk_usuario_escuela FOREIGN KEY (id_escuela)
        REFERENCES escuela_profesional(id_escuela)
) ENGINE=InnoDB;

-- 3. CATEGORIAS
CREATE TABLE categoria (
    id_categoria INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion VARCHAR(255) NULL,
    estado BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;

-- 4. LIBROS (portada guardada como LONGBLOB)
CREATE TABLE libro (
    id_libro INT AUTO_INCREMENT PRIMARY KEY,
    titulo VARCHAR(250) NOT NULL,
    autor VARCHAR(180) NOT NULL,
    isbn VARCHAR(20) UNIQUE,
    id_categoria INT NOT NULL,
    editorial VARCHAR(150) NULL,
    anio_publicacion SMALLINT UNSIGNED NULL,
    descripcion TEXT NULL,
    imagen_portada LONGBLOB NULL,
    estado BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_libro_categoria FOREIGN KEY (id_categoria)
        REFERENCES categoria(id_categoria),
    INDEX idx_libro_titulo (titulo),
    INDEX idx_libro_autor (autor)
) ENGINE=InnoDB;

-- 5. LIBROS POR ESCUELA PROFESIONAL
CREATE TABLE libro_escuela_profesional (
    id_libro INT NOT NULL,
    id_escuela INT NOT NULL,

    PRIMARY KEY (id_libro, id_escuela),
    CONSTRAINT fk_libro_escuela_libro FOREIGN KEY (id_libro)
        REFERENCES libro(id_libro),
    CONSTRAINT fk_libro_escuela_escuela FOREIGN KEY (id_escuela)
        REFERENCES escuela_profesional(id_escuela)
) ENGINE=InnoDB;

-- 6. EJEMPLARES FISICOS (un registro por libro fisico)
CREATE TABLE ejemplar (
    id_ejemplar INT AUTO_INCREMENT PRIMARY KEY,
    id_libro INT NOT NULL,
    codigo_inventario VARCHAR(40) NOT NULL UNIQUE,
    estado ENUM(
        'DISPONIBLE', 'RESERVADO', 'PRESTADO', 'NO_DISPONIBLE'
    ) NOT NULL DEFAULT 'DISPONIBLE',
    ubicacion VARCHAR(100) NULL,
    fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_ejemplar_libro FOREIGN KEY (id_libro)
        REFERENCES libro(id_libro),
    INDEX idx_stock (id_libro, estado)
) ENGINE=InnoDB;

-- 7. RESERVAS
CREATE TABLE reserva (
    id_reserva INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_ejemplar INT NOT NULL,
    fecha_reserva DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_limite_recojo DATETIME NOT NULL,
    estado ENUM(
        'BORRADOR', 'PENDIENTE', 'ATENDIDA', 'CANCELADA', 'VENCIDA'
    ) NOT NULL DEFAULT 'BORRADOR',
    observacion VARCHAR(255) NULL,

    CONSTRAINT fk_reserva_usuario FOREIGN KEY (id_usuario)
        REFERENCES usuario(id_usuario),
    CONSTRAINT fk_reserva_ejemplar FOREIGN KEY (id_ejemplar)
        REFERENCES ejemplar(id_ejemplar),
    INDEX idx_reserva_usuario (id_usuario, estado),
    INDEX idx_reserva_ejemplar (id_ejemplar, estado)
) ENGINE=InnoDB;

-- 8. PRESTAMOS
CREATE TABLE prestamo (
    id_prestamo INT AUTO_INCREMENT PRIMARY KEY,
    id_reserva INT NOT NULL UNIQUE,
    id_bibliotecario INT NOT NULL,
    fecha_prestamo DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_vencimiento DATETIME NOT NULL,
    estado ENUM('ACTIVO', 'VENCIDO', 'DEVUELTO') NOT NULL DEFAULT 'ACTIVO',
    observacion VARCHAR(255) NULL,

    CONSTRAINT fk_prestamo_reserva FOREIGN KEY (id_reserva)
        REFERENCES reserva(id_reserva),
    CONSTRAINT fk_prestamo_bibliotecario FOREIGN KEY (id_bibliotecario)
        REFERENCES usuario(id_usuario),
    INDEX idx_prestamo_estado (estado)
) ENGINE=InnoDB;

-- 9. DEVOLUCIONES
CREATE TABLE devolucion (
    id_devolucion INT AUTO_INCREMENT PRIMARY KEY,
    id_prestamo INT NOT NULL UNIQUE,
    id_bibliotecario INT NOT NULL,
    fecha_devolucion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    condicion_libro ENUM('BUENO', 'REGULAR', 'DANADO') NOT NULL,
    observacion VARCHAR(255) NULL,

    CONSTRAINT fk_devolucion_prestamo FOREIGN KEY (id_prestamo)
        REFERENCES prestamo(id_prestamo),
    CONSTRAINT fk_devolucion_bibliotecario FOREIGN KEY (id_bibliotecario)
        REFERENCES usuario(id_usuario)
) ENGINE=InnoDB;

-- 10. VALIDACIONES FACIALES
-- RESERVA: valida el flujo de reserva; RECOJO y DEVOLUCION:
-- comparan foto registrada con captura presencial.
CREATE TABLE validacion_facial (
    id_validacion INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_bibliotecario INT NULL,
    id_reserva INT NULL,
    id_prestamo INT NULL,
    tipo ENUM('RESERVA', 'RECOJO', 'DEVOLUCION') NOT NULL,
    resultado ENUM('COINCIDE', 'NO_COINCIDE', 'ERROR') NOT NULL,
    distancia DECIMAL(10,6) NULL,
    umbral DECIMAL(10,6) NULL,
    modelo VARCHAR(50) NULL,
    fecha_validacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_validacion_usuario FOREIGN KEY (id_usuario)
        REFERENCES usuario(id_usuario),
    CONSTRAINT fk_validacion_bibliotecario FOREIGN KEY (id_bibliotecario)
        REFERENCES usuario(id_usuario),
    CONSTRAINT fk_validacion_reserva FOREIGN KEY (id_reserva)
        REFERENCES reserva(id_reserva),
    CONSTRAINT fk_validacion_prestamo FOREIGN KEY (id_prestamo)
        REFERENCES prestamo(id_prestamo),
    CONSTRAINT chk_validacion_relacion CHECK (
        (
            tipo = 'RESERVA'
            AND id_reserva IS NOT NULL
            AND id_prestamo IS NULL
        ) OR (
            tipo = 'RECOJO'
            AND id_bibliotecario IS NOT NULL
            AND id_reserva IS NOT NULL
            AND id_prestamo IS NULL
        ) OR (
            tipo = 'DEVOLUCION'
            AND id_bibliotecario IS NOT NULL
            AND id_reserva IS NULL
            AND id_prestamo IS NOT NULL
        )
    ),
    INDEX idx_validacion_usuario (id_usuario),
    INDEX idx_validacion_reserva (id_reserva),
    INDEX idx_validacion_prestamo (id_prestamo)
) ENGINE=InnoDB;

-- 11. MOVIMIENTOS DE INVENTARIO
CREATE TABLE movimiento_inventario (
    id_movimiento INT AUTO_INCREMENT PRIMARY KEY,
    id_ejemplar INT NOT NULL,
    id_usuario_operador INT NOT NULL,
    estado_anterior ENUM(
        'DISPONIBLE', 'RESERVADO', 'PRESTADO', 'NO_DISPONIBLE'
    ) NOT NULL,
    estado_nuevo ENUM(
        'DISPONIBLE', 'RESERVADO', 'PRESTADO', 'NO_DISPONIBLE'
    ) NOT NULL,
    motivo ENUM(
        'RESERVA', 'CANCELACION', 'VENCIMIENTO_RESERVA',
        'PRESTAMO', 'DEVOLUCION', 'MANTENIMIENTO', 'AJUSTE'
    ) NOT NULL,
    observacion VARCHAR(255) NULL,
    fecha_movimiento DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_movimiento_ejemplar FOREIGN KEY (id_ejemplar)
        REFERENCES ejemplar(id_ejemplar),
    CONSTRAINT fk_movimiento_operador FOREIGN KEY (id_usuario_operador)
        REFERENCES usuario(id_usuario),
    INDEX idx_movimiento_ejemplar (id_ejemplar)
) ENGINE=InnoDB;

