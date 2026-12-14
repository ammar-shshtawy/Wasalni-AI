CREATE TABLE areas (
                area_id INT IDENTITY(1,1) PRIMARY KEY,
                area_name NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                country NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                UNIQUE(area_name, country)
            );
CREATE TABLE stops (
                stop_id INT IDENTITY(1,1) PRIMARY KEY,
                stop_name NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                latitude FLOAT(53) NOT NULL
                    CHECK(latitude BETWEEN -90 AND 90),
                longitude FLOAT(53) NOT NULL
                    CHECK(longitude BETWEEN -180 AND 180),
                area_id INT NOT NULL, source NVARCHAR(200) COLLATE Latin1_General_100_BIN2, external_stop_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2, zone_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2,

                FOREIGN KEY (area_id)
                    REFERENCES areas(area_id)
                    ON DELETE NO ACTION
            );
CREATE TABLE transport_modes (
                mode_id INT IDENTITY(1,1) PRIMARY KEY,
                mode_name NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL UNIQUE
            );
CREATE TABLE transport_lines (
                line_id INT IDENTITY(1,1) PRIMARY KEY,
                line_name NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                mode_id INT NOT NULL,
                area_id INT NOT NULL, source NVARCHAR(200) COLLATE Latin1_General_100_BIN2, external_route_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2, route_type INT, route_short_name NVARCHAR(200) COLLATE Latin1_General_100_BIN2,

                FOREIGN KEY (mode_id)
                    REFERENCES transport_modes(mode_id),

                FOREIGN KEY (area_id)
                    REFERENCES areas(area_id)
            );
CREATE TABLE connections (
                        connection_id INT IDENTITY(1,1) PRIMARY KEY,
                        from_stop INT NOT NULL,
                        to_stop INT NOT NULL,
                        line_id INT,
                        mode_id INT NOT NULL,
                        distance FLOAT(53) NOT NULL CHECK(distance >= 0),
                        duration FLOAT(53) NOT NULL CHECK(duration >= 0),
                        fare FLOAT(53),
                        waiting_time FLOAT(53) NOT NULL DEFAULT 0 CHECK(waiting_time >= 0),
                        trip_external_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                        departure_time NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                        arrival_time NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                        source NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                        FOREIGN KEY (from_stop) REFERENCES stops(stop_id),
                        FOREIGN KEY (to_stop) REFERENCES stops(stop_id),
                        FOREIGN KEY (line_id) REFERENCES transport_lines(line_id),
                        FOREIGN KEY (mode_id) REFERENCES transport_modes(mode_id),
                        CHECK(from_stop != to_stop)
                    );
CREATE TABLE disruptions (
                disruption_id INT IDENTITY(1,1) PRIMARY KEY,
                connection_id INT NOT NULL,
                disruption_type NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                extra_delay FLOAT(53) NOT NULL DEFAULT 0 CHECK(extra_delay >= 0),
                is_blocked INT NOT NULL DEFAULT 0 CHECK(is_blocked IN (0,1)),
                is_active INT NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
                FOREIGN KEY (connection_id) REFERENCES connections(connection_id)
                    ON DELETE NO ACTION
            );
CREATE TABLE gtfs_trips (
                trip_external_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL PRIMARY KEY,
                source NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                route_id INT NOT NULL,
                service_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                headsign NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                direction_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                shape_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                FOREIGN KEY (route_id) REFERENCES transport_lines(line_id)
            );
CREATE TABLE gtfs_stop_times (
                trip_external_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                stop_id INT NOT NULL,
                stop_sequence INT NOT NULL,
                arrival_time NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                departure_time NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                arrival_seconds INT,
                departure_seconds INT,
                PRIMARY KEY (trip_external_id, stop_sequence),
                FOREIGN KEY (trip_external_id) REFERENCES gtfs_trips(trip_external_id)
                    ON DELETE CASCADE,
                FOREIGN KEY (stop_id) REFERENCES stops(stop_id)
            );
CREATE TABLE gtfs_frequencies (
                frequency_id INT IDENTITY(1,1) PRIMARY KEY,
                trip_external_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                start_time NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                end_time NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                headway_secs INT NOT NULL,
                FOREIGN KEY (trip_external_id) REFERENCES gtfs_trips(trip_external_id)
                    ON DELETE CASCADE
            );
CREATE TABLE gtfs_services (
                service_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                source NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                monday INT, tuesday INT, wednesday INT,
                thursday INT, friday INT, saturday INT, sunday INT,
                start_date NVARCHAR(200) COLLATE Latin1_General_100_BIN2, end_date NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                PRIMARY KEY (source, service_id)
            );
CREATE TABLE gtfs_shapes (
                source NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                shape_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                point_sequence INT NOT NULL,
                latitude FLOAT(53) NOT NULL,
                longitude FLOAT(53) NOT NULL,
                PRIMARY KEY (source, shape_id, point_sequence)
            );
CREATE TABLE gtfs_fares (
                source NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                fare_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                price FLOAT(53),
                currency NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                payment_method INT,
                transfers INT,
                PRIMARY KEY (source, fare_id)
            );
CREATE TABLE gtfs_fare_rules (
                source NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                fare_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2 NOT NULL,
                origin_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                destination_id NVARCHAR(200) COLLATE Latin1_General_100_BIN2,
                FOREIGN KEY (source, fare_id) REFERENCES gtfs_fares(source, fare_id)
            );
CREATE INDEX idx_stops_area
            ON stops(area_id)
        ;
CREATE UNIQUE INDEX idx_stops_source_external
                ON stops(source, external_stop_id) WHERE source IS NOT NULL AND external_stop_id IS NOT NULL;
CREATE UNIQUE INDEX idx_lines_source_external
                ON transport_lines(source, external_route_id) WHERE source IS NOT NULL AND external_route_id IS NOT NULL;
CREATE INDEX idx_connections_from ON connections(from_stop);
CREATE INDEX idx_connections_to ON connections(to_stop);
CREATE INDEX idx_connections_trip ON connections(trip_external_id);
CREATE INDEX idx_stop_times_stop ON gtfs_stop_times(stop_id);
CREATE INDEX idx_disruptions_connection
                ON disruptions(connection_id);
