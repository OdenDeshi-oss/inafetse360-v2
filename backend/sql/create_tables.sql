-- ============================================================
-- MÓDULO 1 - AUTORREGISTRO DE POSTULANTE (PostgreSQL)
-- Script de creación de tablas + datos seed
-- ============================================================

-- ============================================================
-- 1. TABLAS DE CATÁLOGOS
-- ============================================================

CREATE TABLE IF NOT EXISTS distritos (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(100) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS estado_civil (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(50) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sexo (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(30) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tallas_camisa (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(20) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tallas_pantalon (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(20) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tallas_calzado (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(20) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS grados_instruccion (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(80) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sistemas_pensionarios (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(80) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS bancos (
    id SERIAL PRIMARY KEY,
    descripcion VARCHAR(80) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    orden INT DEFAULT 0,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 2. TABLA PRINCIPAL DE POSTULANTES
-- ============================================================

CREATE TABLE IF NOT EXISTS postulantes_preliminar (
    id SERIAL PRIMARY KEY,
    dni VARCHAR(15) NOT NULL,
    apellido_paterno VARCHAR(80) NOT NULL,
    apellido_materno VARCHAR(80) NOT NULL,
    nombres VARCHAR(80) NOT NULL,
    apellidos_nombres VARCHAR(200) NOT NULL,
    fecha_nacimiento DATE NOT NULL,
    edad INT NOT NULL,
    nacionalidad VARCHAR(50) DEFAULT 'PERUANA',
    estatura VARCHAR(10),
    direccion VARCHAR(100) NOT NULL,
    direccion_reniec VARCHAR(200),
    departamento VARCHAR(50),
    provincia VARCHAR(50),
    distrito_id INT NOT NULL,
    distrito_reniec VARCHAR(50),
    celular VARCHAR(9) NOT NULL,
    celular_secundario VARCHAR(9),
    correo VARCHAR(120),
    estado_civil_id INT NOT NULL,
    sexo_id INT NOT NULL,
    talla_camisa_id INT,
    talla_pantalon_id INT,
    talla_calzado_id INT,
    grado_instruccion_id INT NOT NULL,
    sistema_pensionario_id INT NOT NULL,
    banco_id INT,
    puesto VARCHAR(100),
    empresa VARCHAR(100),
    tiempo_trabajo VARCHAR(50),
    contacto_nombre VARCHAR(150) NOT NULL,
    contacto_parentesco VARCHAR(50) NOT NULL,
    contacto_celular VARCHAR(9) NOT NULL,
    foto_url VARCHAR(500),
    foto_banco_url VARCHAR(500),
    fecha_registro TIMESTAMP DEFAULT NOW(),
    fecha_actualizacion TIMESTAMP,
    ip_registro VARCHAR(45),
    reingreso BOOLEAN DEFAULT FALSE,
    activo BOOLEAN DEFAULT TRUE,

    CONSTRAINT fk_distrito FOREIGN KEY (distrito_id) REFERENCES distritos(id),
    CONSTRAINT fk_estado_civil FOREIGN KEY (estado_civil_id) REFERENCES estado_civil(id),
    CONSTRAINT fk_sexo FOREIGN KEY (sexo_id) REFERENCES sexo(id),
    CONSTRAINT fk_talla_camisa FOREIGN KEY (talla_camisa_id) REFERENCES tallas_camisa(id),
    CONSTRAINT fk_talla_pantalon FOREIGN KEY (talla_pantalon_id) REFERENCES tallas_pantalon(id),
    CONSTRAINT fk_talla_calzado FOREIGN KEY (talla_calzado_id) REFERENCES tallas_calzado(id),
    CONSTRAINT fk_grado FOREIGN KEY (grado_instruccion_id) REFERENCES grados_instruccion(id),
    CONSTRAINT fk_pension FOREIGN KEY (sistema_pensionario_id) REFERENCES sistemas_pensionarios(id),
    CONSTRAINT fk_banco FOREIGN KEY (banco_id) REFERENCES bancos(id)
);

CREATE INDEX idx_postulante_dni ON postulantes_preliminar(dni);
CREATE INDEX idx_postulante_fecha ON postulantes_preliminar(fecha_registro);
CREATE INDEX idx_postulante_activo ON postulantes_preliminar(activo);

-- ============================================================
-- 3. TABLA DE ADMINISTRADORES
-- ============================================================

CREATE TABLE IF NOT EXISTS admin_usuarios (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nombre_completo VARCHAR(150) NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    fecha_creacion TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 4. DATOS SEED
-- ============================================================

INSERT INTO distritos (descripcion, orden) VALUES
('Ate', 1), ('Barranco', 2), ('Breña', 3), ('Carabayllo', 4),
('Cercado de Lima', 5), ('Chaclacayo', 6), ('Chorrillos', 7),
('Cieneguilla', 8), ('Comas', 9), ('El Agustino', 10),
('Independencia', 11), ('Jesús María', 12), ('La Molina', 13),
('La Victoria', 14), ('Lince', 15), ('Los Olivos', 16),
('Lurigancho', 17), ('Lurín', 18), ('Magdalena del Mar', 19),
('Miraflores', 20), ('Pachacámac', 21), ('Pucusana', 22),
('Pueblo Libre', 23), ('Puente Piedra', 24), ('Punta Hermosa', 25),
('Punta Negra', 26), ('Rímac', 27), ('San Bartolo', 28),
('San Borja', 29), ('San Isidro', 30), ('San Juan de Lurigancho', 31),
('San Juan de Miraflores', 32), ('San Luis', 33), ('San Martín de Porres', 34),
('San Miguel', 35), ('Santa Anita', 36), ('Santa María del Mar', 37),
('Santa Rosa', 38), ('Santiago de Surco', 39), ('Surquillo', 40),
('Villa El Salvador', 41), ('Villa María del Triunfo', 42),
('Callao', 43), ('Bellavista', 44), ('Carmen de la Legua', 45),
('La Perla', 46), ('La Punta', 47), ('Ventanilla', 48);

INSERT INTO estado_civil (descripcion, orden) VALUES
('Soltero(a)', 1), ('Casado(a)', 2), ('Divorciado(a)', 3),
('Viudo(a)', 4), ('Conviviente', 5);

INSERT INTO sexo (descripcion, orden) VALUES
('Masculino', 1), ('Femenino', 2);

INSERT INTO tallas_camisa (descripcion, orden) VALUES
('XS', 1), ('S', 2), ('M', 3), ('L', 4), ('XL', 5), ('XXL', 6);

INSERT INTO tallas_pantalon (descripcion, orden) VALUES
('26', 1), ('28', 2), ('30', 3), ('32', 4), ('34', 5),
('36', 6), ('38', 7), ('40', 8), ('42', 9);

INSERT INTO tallas_calzado (descripcion, orden) VALUES
('35', 1), ('36', 2), ('37', 3), ('38', 4), ('39', 5),
('40', 6), ('41', 7), ('42', 8), ('43', 9), ('44', 10);

INSERT INTO grados_instruccion (descripcion, orden) VALUES
('Primaria Incompleta', 1), ('Primaria Completa', 2),
('Secundaria Incompleta', 3), ('Secundaria Completa', 4),
('Técnico Incompleto', 5), ('Técnico Completo', 6),
('Universitario Incompleto', 7), ('Universitario Completo', 8),
('Maestría', 9), ('Doctorado', 10);

INSERT INTO sistemas_pensionarios (descripcion, orden) VALUES
('ONP', 1), ('AFP Integra', 2), ('AFP Prima', 3),
('AFP Profuturo', 4), ('AFP Habitat', 5), ('Sin sistema', 6);

INSERT INTO bancos (descripcion, orden) VALUES
('BCP', 1), ('Interbank', 2), ('BBVA', 3), ('Scotiabank', 4),
('BanBif', 5), ('Banco de la Nación', 6), ('Caja Arequipa', 7),
('Caja Huancayo', 8), ('Caja Piura', 9), ('Otro', 10);

-- Admin default (password: admin123) - regenerar hash en producción
INSERT INTO admin_usuarios (username, password_hash, nombre_completo) VALUES
('admin', '$2b$12$LJ3m4ys3Lk0TSwMCfVCZJOGbIVYQpGKXsQzVQ8/5YJF3MZi3qKXOa', 'Administrador Principal');
